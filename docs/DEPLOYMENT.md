# Deployment

## Why not Vercel

The Vercel build fails with `PYTHON_ENTRYPOINT_NOT_FOUND`. Vercel runs Python as short-lived serverless functions
that must export a web handler (`app`, `application` or `handler`). Streamlit is a long-running server that keeps a
WebSocket open to every browser tab, so it cannot run there, and no change to `app.py` fixes that.
Use a host that runs a normal process.

## Option 1: Streamlit Community Cloud (recommended, free)

1. Push the repo to GitHub (done: `Swas00/campuspulse`). Private repos work; you grant access when you sign in.
2. Go to <https://share.streamlit.io>, sign in with GitHub and choose **Create app**.
3. Repository `Swas00/campuspulse`, branch `main`, main file path `app.py`.
4. Under **Advanced settings** pick Python 3.12 or 3.13.
5. Deploy. Dependencies come from `requirements.txt`. No secrets are needed.

## Option 2: Hugging Face Spaces

Create a Space with the **Streamlit** SDK, push this repo to it, and keep `app.py` and `requirements.txt` at the root.

## Option 3: Render, Railway or Fly.io

Use a web service with:

- Build command: `pip install -r requirements.txt`
- Start command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`

## Notes

- The `.cache/` folder is not deployed. On a fresh host the first request fetches live data; if the API is
  unreachable the app shows a labelled simulation.
- Map tiles and Google Fonts load from the visitor's browser, so they need internet access on the client side.
