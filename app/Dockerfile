# Μικρό base image — μόνο ό,τι χρειάζεται για να τρέξει Python
FROM python:3.12-slim

WORKDIR /app

# Πρώτα το requirements.txt μόνο του — Docker layer caching:
# αν δεν άλλαξε το requirements.txt, το "pip install" ΔΕΝ ξανατρέχει
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Μετά ο υπόλοιπος κώδικας (app.py, tests/)
COPY . .

EXPOSE 5000

CMD ["python", "app.py"]
