"""Single entry point for the container: FastAPI API (+ mock systems) with the Gradio UI mounted at /."""
import gradio as gr
from api.main import app as api_app
from ui.gradio_app import build
app = gr.mount_gradio_app(api_app, build(), path="/")
