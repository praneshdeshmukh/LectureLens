# LectureLens frontend

Extract the ZIP contents directly into LectureLens\frontend-ts. Use Node.js 22.12+ or 24.
In a VS Code terminal at the project root, run

    cd frontend-ts
    npm ci
    npm run dev

Open the Local URL printed by Vite. Try the three sample questions and click a timestamp to seek the bundled silent clip. The sample has predefined answers. Chat history lasts until you clear it, change lectures or refresh.

## Connect your API

Run Ollama and start FastAPI in a separate terminal at the LectureLens root.

    python -m uvicorn api.main:app --reload

Check http://127.0.0.1:8000/docs against these assumed routes. Edit api.ts to match your route names, request fields and response fields. The server must implement both operations for live chat.

- POST /ingest receives {"url":"https://www.youtube.com/watch?v=eMlx5fFNoYc"} and returns {"video_id":"eMlx5fFNoYc","title":"Attention"}. Title is optional.
- POST /ask receives {"video_id":"eMlx5fFNoYc","question":"What is masking?"} and returns {"answer":"Masking prevents future tokens from influencing earlier tokens. [Source 1](https://www.youtube.com/watch?v=eMlx5fFNoYc&t=709s)"}

The Vite development proxy strips /api before forwarding to FastAPI. For a deployed build configure the same proxy on the web server. The player needs internet and a video that permits embedding. The UI renders plain text and the citation format above. No keys belong in frontend code.

## Files

- main.tsx contains the player, chat state and timestamp controls.
- style.css handles layout and mobile styling.
- api.ts handles both requests.
- vite.config.ts sets the backend address.

Run npm run build to produce dist.
