from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>Project A · Baseline</title>
    <style>
      body {
        font-family: "Segoe UI", system-ui, sans-serif;
        margin: 0;
        background: #f4f5f7;
        color: #1f2933;
      }
      header {
        padding: 1.5rem;
        background: #fff;
        border-bottom: 1px solid #e2e8f0;
      }
      main {
        padding: 2rem;
      }
      .task {
        padding: 1rem;
        background: #fff;
        border-radius: 8px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.05);
      }
      .note {
        margin-top: 1rem;
        color: #64748b;
      }
    </style>
  </head>
  <body>
    <header>
      <h1>Project A · Task View (Baseline)</h1>
      <p class="note">No real-time collaboration indicator is rendered in this baseline view.</p>
    </header>
    <main>
      <section class="task">
        <h2 id="task-title">Design roadmap kickoff</h2>
        <p id="task-desc">
          The baseline client simply shows the current task description without any collaborator awareness or
          cursor overlays. Everyone sees the same static attraction.
        </p>
        <div class="note">
          Users must refresh to see updates from others, and no presence metadata is surfaced.
        </div>
      </section>
    </main>
  </body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the baseline project page without collaboration indicators."""
    return HTMLResponse(BASE_HTML)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.server:app", host="127.0.0.1", port=8000, reload=False)
