Using Miniconda3 as a Python package manager.

1. Create a Conda environment with a stable Python version

```bash
conda create -n cortado-smarty python=3.11
```

2. Activate it

```bash
conda activatey cortado-smarty
```

3. Install FastAPI

```bash
pip install fastapi uvicorn
pip install requests
```

How to run?

```bash
uvicorn src.main.app --reload
```
