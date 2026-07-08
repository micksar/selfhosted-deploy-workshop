from flask import Flask, jsonify
import os

app = Flask(__name__)

# Το APP_SECRET_KEY έρχεται από ένα GitHub Secret (APP_SECRET_KEY).
# Το deploy.yml το γράφει σε ένα .env αρχείο ΠΑΝΩ στον server, τη στιγμή του
# deploy. Δεν είναι ΠΟΤΕ γραμμένο εδώ μέσα ή στο git — μόνο ένα fallback
# τιμή για local development, ώστε το app να τρέχει και χωρίς .env.
app.config["SECRET_KEY"] = os.environ.get("APP_SECRET_KEY", "dev-only-insecure-key")

APP_VERSION = os.environ.get("APP_VERSION", "0.0.0-local")


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "version": APP_VERSION}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
