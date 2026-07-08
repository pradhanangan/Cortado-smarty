Using Miniconda3 as a Python package manager.

1. Create a Conda environment with a stable Python version

```bash
conda create -n cortado-smarty python=3.11
```

2. Activate it

```bash
conda activate cortado-smarty
```

3. Install FastAPI

```bash
pip install fastapi uvicorn
pip install requests
```

How to run?

```bash
uvicorn src.main:app --reload
```

This service expects an [Ollama](https://ollama.com) server running locally at
`http://127.0.0.1:11434` with the `phi` model pulled. You can override the host/model via
environment variables — see `.env.example`.

## Running tests

```bash
pip install -r requirements-dev.txt
pytest
```
