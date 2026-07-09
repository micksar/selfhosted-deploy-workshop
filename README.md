# Self-Hosted Deploy Workshop
### Mellon Group · FinTech DevOps Bootcamp · Module 8 — Live Demo

Ένα ελάχιστο, πλήρως δουλεμένο παράδειγμα CI/CD με GitHub Actions:
ένα Flask API με μόνο ένα endpoint (`/health`), CI στο `staging`, και
πραγματικό deploy στο `master` σε ένα self-hosted runner που τρέχει πίσω
από nginx. Σχεδιασμένο για να τρέξει **live στο μάθημα**.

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
┌───────────────────────────────────────────┐
│   deploy.yml  (runs-on: self-hosted)        │
│   pip install → pytest → γράφει app/.env    │
│   (από GitHub Secret) → systemctl --user     │
│   restart flaskapp → curl /health            │
└───────────────────────────────────────────┘
        │
        ▼
   nginx :80  ──proxy_pass──►  Flask :5000  ──► GET /health
```

---

## Δομή Repository

```
selfhosted-deploy-workshop/
├── app/
│   ├── app.py                    ← Flask API, ΜΟΝΟ /health
│   ├── requirements.txt
│   └── tests/
│       └── test_health.py        ← 2 unit tests
│
├── server-setup/
│   ├── nginx-flaskapp.conf       ← reverse proxy config (one-time setup)
│   └── flaskapp.service          ← systemd --user unit (one-time setup)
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

### 3. One-time server setup (nginx + systemd)

Αυτά γίνονται **μία φορά**, χειροκίνητα, πριν το πρώτο deploy — ΔΕΝ είναι
μέρος του pipeline. Στο μάθημα, κάνε τα live πριν καλέσεις το πρώτο deploy.

```bash
# α) nginx
sudo apt install -y nginx        # ή brew install nginx σε macOS
sudo cp server-setup/nginx-flaskapp.conf /etc/nginx/sites-available/flaskapp
sudo ln -s /etc/nginx/sites-available/flaskapp /etc/nginx/sites-enabled/flaskapp
sudo nginx -t
sudo systemctl reload nginx

# β) systemd --user service για το Flask app
mkdir -p ~/.config/systemd/user
cp server-setup/flaskapp.service ~/.config/systemd/user/flaskapp.service
# άνοιξε το αντιγραμμένο αρχείο και άλλαξε ΟΛΑ τα WORKDIR_PLACEHOLDER
# με το πραγματικό path όπου θα κάνει checkout ο runner (βλέπε βήμα 4)
nano ~/.config/systemd/user/flaskapp.service

loginctl enable-linger $USER     # ΚΡΙΣΙΜΟ: κρατάει το service ζωντανό
                                   # χωρίς να χρειάζεται active login session
systemctl --user daemon-reload
systemctl --user enable --now flaskapp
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

**Σημείωση path:** ο runner κάνει checkout το repo μέσα σε
`actions-runner/_work/selfhosted-deploy-workshop/selfhosted-deploy-workshop/`.
Αυτό είναι το path που πρέπει να βάλεις στο `flaskapp.service` (βήμα 3β).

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
curl http://localhost:5000/health     # απευθείας στο Flask, port 5000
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
```

---

## Troubleshooting

**Ο self-hosted runner δεν εμφανίζεται "Idle" στο GitHub:**
→ Βεβαιώσου ότι το `./run.sh` (ή το service) τρέχει ακόμα στο τερματικό/μηχάνημα.

**`systemctl --user restart flaskapp` αποτυγχάνει μέσα στο CI step:**
→ Έλεγξε ότι έκανες `loginctl enable-linger $USER` — χωρίς αυτό, η user
systemd session "πεθαίνει" όταν δεν υπάρχει active login, και ο runner
(που τρέχει ως background process) δεν μπορεί να μιλήσει στο systemd.

**Health check αποτυγχάνει μετά το deploy:**
→ `systemctl --user status flaskapp` και `journalctl --user -u flaskapp -f`
για να δεις γιατί δεν ξεκίνησε (συνήθως: λάθος path στο `WorkingDirectory`).

**`git commit --allow-empty` — γιατί;**
→ Χρήσιμο για να trigger-άρεις ένα workflow χωρίς να αλλάξεις πραγματικό κώδικα.




### Change for staging branch ci run