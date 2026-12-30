# TRACE on Vercel

This is a private, single-owner testing deployment on the Hobby plan. The Next.js frontend and FastAPI service use the same origin. Access requires a random owner key. Sign out before leaving a shared device. Do not share the key or use this as a multi-user service.

## Local folder

Open `/local` in desktop Chrome or Edge and choose a folder. TRACE remembers one read-only directory handle in IndexedDB for this browser profile and origin. If permission expires, select **Allow read access**. The file list includes only CSV, XLSX and XLS files directly in the folder.

While the Local folder page is visible, TRACE checks the folder about every five seconds. It catches up when you return. It reads the contents of the selected file and files with saved investigations, checking their SHA-256 hashes when metadata changes and at least once a minute during normal polling. The browser needs to be open and have read permission. No background service runs when the site is closed.

When a file changes, TRACE recalculates the saved questions for that filename and updates the evidence, charts and timestamps in place. Each question keeps its history slot. If a file disappears or a calculation fails, the last successful answer remains visible with a warning. Restoring the filename lets TRACE retry automatically. Renaming a file adds it as a separate source.

Local mode accepts UTF-8 comma-separated CSV or the first worksheet with plain values. Limits are 25 MB, 100,000 rows, 256 columns and 2 million cells. Questions use exact column names, up to four measures, one group and up to eight filters with a single joining operator. A browser worker parses the file and calculates the measurements. No file, question or result is sent to the server. Sign-in and page assets still use the network.

The latest 20 questions, results and supporting evidence are stored in IndexedDB, including filenames, group names, filter values and source hashes. **Run again** starts a new manual investigation. **Disconnect** forgets the folder and its history without modifying files. Signing out alone preserves local history. On shared devices disconnect before signing out and revoke the site's folder permission in browser settings.

## Hosted upload testing

Upload a UTF-8 CSV or an XLSX or XLS workbook up to 4 MB. Use the first worksheet and plain values. The limit is 100,000 data rows. Ask a question such as “Compare total Sales and total Cost by Region where Sales >= 10 and Cost < 50” with the actual column names from your file.

The hosted service handles structured calculations directly and uses Qwen2.5 0.5B Instruct on its own CPU for natural-language planning and reply composition. The first model request on a cold server loads pinned public weights from Hugging Face and checks the SHA-256 digest. Planning uses the question, column names and types. Reply generation selects from approved supporting sentences and follow-up questions. TRACE supplies all numbers from verified evidence. The original local model and PostgreSQL database stay on the development machine.

After a comparison by Region, try **What about average Sales?**, **Only West** and **How did you calculate that?** using a group present in the results. Each reply is a separate private record linked to the preceding question. Open **Investigations** to resume a conversation. The calculation panel shows the model used for reply composition when generation succeeds. If it is unavailable, TRACE can still render verified results for questions that skip model planning.

The hosted service stores source files, profiles and complete investigations as private objects in Vercel Blob. Temporary dataset files are discarded after processing. History loads metadata records individually, so this setup is suited to small test workspaces. Keep original files separately. Free plan usage limits apply.

## Redeploy from the repository root

Use a signed-in Vercel CLI. Run the backend tests and Ruff, then frontend type checking, lint and Vitest. Use the staged directory for deployment. It contains only the approved source files and Vercel project link.

```powershell
backend\.venv\Scripts\python.exe scripts/stage_vercel.py
if ($LASTEXITCODE -ne 0) { throw "Staging failed" }
Push-Location .trace-hosting/site
try {
    vercel deploy --prod --scope ihte-s
} finally {
    Pop-Location
}
```

For a fresh checkout, link the staged directory to the existing project with `vercel link --project trace --scope ihte-s` before deployment. Decline pulling environment variables. Keep the production-only private Blob store connection and sensitive `TRACE_ACCESS_KEY` in Vercel. Rotate the key by replacing it with a new random value of at least 32 bytes and redeploying. Retire old deployments if rotating a compromised key. Never stage environment files, local uploads, credentials or model weights.

After deployment check that anonymous reads return 401, sign in, upload a small file, compare two metrics and ask follow-ups. Verify `reply_model`, the saved evidence, the conversation after reload and refusal of unrelated requests. Sign out and confirm anonymous reads return 401 again. Git pushes do not automatically deploy this staged project.
