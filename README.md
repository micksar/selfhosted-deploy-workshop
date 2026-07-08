# Self-Hosted Deploy Workshop
### Mellon Group · FinTech DevOps Bootcamp · Module 8 — Live Demo

Ένα ελάχιστο, πλήρως δουλεμένο παράδειγμα CI/CD με GitHub Actions:
ένα Flask API με μόνο ένα endpoint (`/health`), CI στο `staging`, και
πραγματικό deploy στο `master` σε ένα self-hosted runner, ΜΕΣΩ Docker,
πίσω από nginx. Σχεδιασμένο για να τρέξει **live στο μάθημα**.

Το app δεν εγκαθίσταται ποτέ "στο χέρι" πάνω στον server (κανένα venv,
κανένα systemd service) — τρέχει αποκλειστικά μέσα σε Docker container.
Το μόνο που εγκαθίσταται μία φορά στον server είναι το Docker και το nginx.

---

## Τι θα δεις να δουλεύει

```
push σε "staging"
        │
        ▼
┌───────────────────┐
│   ci.yml           │  pip install → pytest → "notify" (secret παράδειγμα)
│   (GitHub-hosted)   │
└───────────────────┘

push σε "master"  (ή Run workflow από το UI)
        │
        ▼
┌────────────────────────────────────────────────┐
│   deploy.yml  (runs-on: self-hosted)             │
│   docker build → docker run --rm (tests) →        │
│   γράφει app/.env (από GitHub Secret) →            │
│   docker stop/rm παλιό container →                 │
│   docker run -d νέο container → curl /health        │
└────────────────────────────────────────────────┘
        │
        ▼
   nginx :80  ──proxy_pass──►  Docker container :5000  ──► GET /health
```

---

## Δομή Repository

```
selfhosted-deploy-workshop/
├── app/
│   ├── app.py                    ← Flask API, ΜΟΝΟ /health
│   ├── Dockerfile                ← packaged σε image, τρέχει το app
│   ├── requirements.txt
│   └── tests/
│       └── test_health.py        ← 2 unit tests
│
├── server-setup/
│   └── nginx-flaskapp.conf       ← reverse proxy config (one-time setup)
│
├── .github/workflows/
│   ├── ci.yml                    ← push σε staging + manual trigger
│   └── deploy.yml                ← push σε master + manual trigger, self-hosted
│
├── .env.example
├── .gitignore
└── README.md
```

---

## Setup — πριν το μάθημα (ή στην αρχή, live)

### 1. Δημιούργησε το repo στο GitHub

```bash
cd selfhosted-deploy-workshop
git init
git add .
git commit -m "init: self-hosted deploy workshop"
git branch -M master
git remote add origin https://github.com/<εσύ>/selfhosted-deploy-workshop.git
git push -u origin master

git checkout -b staging
git push -u origin staging
git checkout master
```

### 2. Πρόσθεσε τα GitHub Secrets

Settings → **Secrets and variables → Actions → New repository secret**

| Secret Name              | Τιμή (demo)                          | Χρησιμοποιείται σε |
|---------------------------|---------------------------------------|--------------------|
| `APP_SECRET_KEY`          | π.χ. `super-secret-flask-key-123`     | `deploy.yml` — γράφεται στο `app/.env` πάνω στον server |
| `STAGING_NOTIFY_WEBHOOK`  | π.χ. `https://example.com/notify`     | `ci.yml` — demo notify step |

### 3. One-time server setup (Docker + nginx)

Αυτά γίνονται **μία φορά**, χειροκίνητα, πριν το πρώτο deploy — ΔΕΝ είναι
μέρος του pipeline. Στο μάθημα, κάνε τα live πριν καλέσεις το πρώτο deploy.
Το ίδιο το Flask app δεν εγκαθίσταται ποτέ εδώ — μόνο τα δύο εργαλεία
(Docker, nginx) που το φιλοξενούν.

```bash
# α) Docker
curl -fsSL https://get.docker.com | sh          # ή ό,τι εγκαταστάτη ταιριάζει στο OS σου
sudo usermod -aG docker $USER                    # ώστε ο χρήστης του runner να τρέχει docker χωρίς sudo
newgrp docker                                    # ή κάνε logout/login για να πιάσει το group

# β) nginx
sudo apt install -y nginx        # ή brew install nginx σε macOS
sudo cp server-setup/nginx-flaskapp.conf /etc/nginx/sites-available/flaskapp
sudo ln -s /etc/nginx/sites-available/flaskapp /etc/nginx/sites-enabled/flaskapp
sudo nginx -t
sudo systemctl reload nginx
```

### 4. Εγκατάσταση self-hosted runner (live στο μάθημα)

Στο GitHub repo: **Settings → Actions → Runners → New self-hosted runner**.
Το GitHub δείχνει έτοιμες εντολές, ειδικά για το OS σου. Γενικά:

```bash
mkdir actions-runner && cd actions-runner
# κατέβασε το πακέτο (η ακριβής εντολή δίνεται από το GitHub UI, με version)
curl -o actions-runner.tar.gz -L https://github.com/actions/runner/releases/download/<version>/actions-runner-<os>-<version>.tar.gz
tar xzf actions-runner.tar.gz

# register — token από το ίδιο UI screen
./config.sh --url https://github.com/<εσύ>/selfhosted-deploy-workshop --token <TOKEN>

# τρέξε τον runner στο foreground (demo) ή σαν service (μόνιμο)
./run.sh
# ή:
sudo ./svc.sh install
sudo ./svc.sh start
```

**Σημείωση:** επειδή το app τρέχει μέσα σε Docker container, δεν χρειάζεται
να ξέρεις ή να ρυθμίσεις πουθενά το ακριβές path όπου ο runner κάνει
checkout το repo (σε αντίθεση με ένα systemd service, που θα χρειαζόταν
hardcoded `WorkingDirectory`). Το `docker build -t flaskapp:latest ./app`
στο `deploy.yml` δουλεύει με σχετικό path, όπου κι αν βρίσκεται ο checkout.

---

## Δοκίμασέ το

```bash
# 1) CI στο staging
git checkout staging
git commit --allow-empty -m "test: trigger CI"
git push origin staging
# Πήγαινε Actions tab → βλέπεις το "CI (staging)" να τρέχει σε GitHub-hosted runner

# 2) Deploy στο master
git checkout master
git merge staging
git push origin master
# Πήγαινε Actions tab → βλέπεις το "Deploy (master)" να τρέχει στο ΔΙΚΟ ΣΟΥ runner (self-hosted)

# 3) Δες το live
curl http://localhost/health          # μέσω nginx, port 80
curl http://localhost:5000/health     # απευθείας στο container, port 5000

# 4) Δες το container
docker ps                             # βλέπεις το "flaskapp" container να τρέχει
docker logs flaskapp                  # logs του Flask process μέσα στο container
```

**Manual trigger από το UI:** Actions tab → επίλεξε workflow → **Run workflow** →
Run workflow (δουλεύει και για τα δύο, χάρη στο `workflow_dispatch`).

---

## Key Concepts Cheatsheet

```yaml
# Trigger σε συγκεκριμένο branch + manual button
on:
  push:
    branches: [master]
  workflow_dispatch: {}

# Self-hosted runner αντί για GitHub-hosted
jobs:
  deploy:
    runs-on: self-hosted        # όχι ubuntu-latest

# Secret ως env variable, ΠΟΤΕ hardcoded
env:
  SECRET_KEY: ${{ secrets.APP_SECRET_KEY }}

# Build → test μέσα στο image → run
docker build -t flaskapp:latest ./app
docker run --rm flaskapp:latest pytest tests -v
docker run -d --name flaskapp --restart unless-stopped -p 5000:5000 --env-file app/.env flaskapp:latest
```

---

## Troubleshooting

**Ο self-hosted runner δεν εμφανίζεται "Idle" στο GitHub:**
→ Βεβαιώσου ότι το `./run.sh` (ή το service) τρέχει ακόμα στο τερματικό/μηχάνημα.

**`docker: permission denied while trying to connect to the Docker daemon socket`:**
→ Ο χρήστης του runner δεν είναι στην ομάδα `docker`. Τρέξε
`sudo usermod -aG docker $USER` και μετά κάνε logout/login (ή restart τον
runner) ώστε να πιάσει το νέο group.

**`docker: Error response from daemon: Conflict. The container name "/flaskapp" is already in use`:**
→ Το βήμα "Stop & remove previous container" απέτυχε σιωπηλά ή δεν έτρεξε.
Τρέξε χειροκίνητα `docker rm -f flaskapp` και ξαναδοκίμασε το deploy.

**Health check αποτυγχάνει μετά το deploy:**
→ `docker ps -a` για να δεις αν το container έκλεισε αμέσως, και
`docker logs flaskapp` για να δεις γιατί (συνήθως: λάθος στο `.env`, ή
crash στο Flask κατά το startup).

**`git commit --allow-empty` — γιατί;**
→ Χρήσιμο για να trigger-άρεις ένα workflow χωρίς να αλλάξεις πραγματικό κώδικα.
