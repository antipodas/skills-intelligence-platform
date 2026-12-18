"""Skills Intelligence Platform, Viewo Telecom Global Talent.

Entry point. All logic lives in src/ package.
Architecture: config → database → queries → services → app_builder
"""
import os
from src.app_builder import create_app

if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("GRADIO_SERVER_PORT", "8000"))
    app.launch(server_name="0.0.0.0", server_port=port)
