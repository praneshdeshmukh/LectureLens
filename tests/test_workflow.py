"""Offline workflow tests. Real HTTP handlers and FFmpeg, deterministic model doubles."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from fastapi.testclient import TestClient
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
VID = 'abcdefghijk'
PATH = '/visual-index/'+VID

class Index:
    def __init__(self,d):
        self.d=d
    def add(self,x):
        self.x=x
        self.ntotal=len(x)
    def search(self,x,k):
        scores=x@self.x.T
        order=np.argsort(-scores)[:,:k]
        return np.take_along_axis(scores,order,axis=1),order

def save(index,path):
    with open(path,'wb') as f:
        np.save(f,index.x)

def load(path):
    x=np.load(path)
    index=Index(x.shape[1])
    index.add(x)
    return index

class Encoder:
    def __init__(self,name,**kw):
        self.d=512 if 'clip' in name else 384
    def encode(self,x,**kw):
        return np.ones((len(x),self.d),dtype='float32')/np.sqrt(float(self.d))
    def predict(self,x):
        return np.ones(len(x))

def chat(messages,**kw):
    system=messages[0]['content']
    if system.startswith('Translate'):
        src=json.loads(messages[-1]['content'])['text']
        out='What is a line?' if '?' in src else 'A line is straight.'
        if '[Source 1]' in src:
            out=('रेखा सीधी है।' if 'Devanagari' in system else 'Line seedhi hai.')+' [Source 1]'
        text=json.dumps({'translation':out})
    elif kw.get('format')=='json':
        text=json.dumps(dict(supported=True,reason='Defined',category='conceptual'))
    else:
        text='A line is straight. [Source 1]'
    return {'message':{'content':text}}

class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        track=NS(language_code='hi-IN',is_generated=True,is_translatable=False,
                 fetch=lambda:[NS(start=0,duration=29,text='रेखा सीधी है।')])
        fake=NS(YouTubeTranscriptApi=lambda:NS(list=lambda vid:[track]),
                TranscriptsDisabled=LookupError,NoTranscriptFound=LookupError,VideoUnavailable=LookupError)
        modules=patch.dict(sys.modules,{'youtube_transcript_api':fake,
            'sentence_transformers':NS(SentenceTransformer=Encoder,CrossEncoder=Encoder),
            'rank_bm25':NS(BM25Okapi=lambda x:NS(get_scores=lambda q:np.zeros(len(x)))),
            'faiss':NS(IndexFlatIP=Index,write_index=save,read_index=load)})
        modules.start()
        cls.addClassCleanup(modules.stop)
        from api.main import app
        cls.client=TestClient(app)
        cls.addClassCleanup(cls.client.close)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)
        self.enterContext(patch('utils.llm_provider.chat',side_effect=chat))
        from services.upload_service import _states
        _states.clear()
        response=self.client.post('/ingest',json={'url':'https://youtu.be/'+VID})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(json.loads(Path('data',VID,'chunks.json').read_text())[0]['text'],'A line is straight.')

    def upload(self,data):
        return self.client.post(PATH,content=data,headers={'Content-Type':'video/mp4'})

    def test_upload(self):
        data=(ROOT/'frontend-ts/public/sample.mp4').read_bytes()
        self.assertEqual(self.upload(data).status_code,202)
        state=self.client.get(PATH).json()
        self.assertEqual(state['state'],'ready',state)
        hit=self.client.post('/visual-search',json=dict(video_id=VID,query='line')).json()['results'][0]
        self.assertTrue(self.client.get(hit['image_url']).content.startswith(b'\xff\xd8'))
        response=self.client.post('/ask',json=dict(video_id=VID,question='Line kya hai?',language='hi'))
        self.assertEqual(response.status_code,200,response.text)
        self.assertIn('रेखा',response.json()['answer'])
        self.assertEqual(response.json()['sources'][0]['frame']['timestamp'],0)
        with self.assertLogs('services.upload_service',level='ERROR'):
            self.upload(b'bad')
        state=self.client.get(PATH).json()
        self.assertEqual(state['state'],'error')
        self.assertTrue(state['available'])
        self.upload(data)
        self.assertIn('cached',self.client.get(PATH).json()['message'])
        self.assertFalse(list(Path('data').rglob('input.mp4')))

    def test_validation(self):
        self.assertEqual(self.upload(b'').status_code,400)
        self.assertEqual(self.client.post(PATH,content=b'abc').status_code,415)
        self.assertEqual(self.client.get('/visual-index/invalid').status_code,422)
        self.assertEqual(self.client.post('/ingest',json={'url':'https://example.org/'+VID}).status_code,400)
        from ingestion.language_processor import translate
        with self.assertRaises(ValueError):
            translate('Test [Source 3]','hi')

    def test_summary(self):
        with patch('services.summary_service.summarize_group',return_value=dict(start_time=0,end_time=29,summary='A line is straight. [Source 1]')) as generate:
            for lang in ['en','hinglish','hinglish']:
                res=self.client.post('/summary',json=dict(video_id=VID,language=lang))
                self.assertEqual(res.status_code,200,res.text)
            self.assertIn('seedhi',res.json()['sections'][0]['summary'])
            self.assertEqual(generate.call_count,2)
