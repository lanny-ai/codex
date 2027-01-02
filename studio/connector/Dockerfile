# AI Momentum Studio connector image. Build from the repository root:
#   docker build -f studio/connector/Dockerfile .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 BUILDROOM_USAGE_LOG=stdout
WORKDIR /app
COPY studio/connector/server.py studio/connector/builders.py studio/connector/join.py studio/connector/usage.py studio/connector/billing.py studio/connector/bonus_check.py studio/connector/community.py studio/connector/dashboard.html studio/connector/guide.html studio/connector/plans.html studio/connector/welcome.html studio/connector/upsells.py studio/connector/upgrade.html studio/connector/upgrade.json studio/connector/upgrade-first.md studio/connector/upgrade-platinum.md studio/connector/plans-hero.jpg studio/connector/plans-file.jpg studio/connector/plans-desk.jpg studio/connector/start.html studio/connector/skydive.html studio/connector/example-review.html studio/connector/example-build.html studio/connector/example-onepage.html studio/connector/example-offer-page.html studio/connector/example-sales-script.html studio/connector/example-referrals.html /app/studio/connector/
COPY studio/skills /app/studio/skills
COPY studio/rollout/releases/README.md /app/studio/rollout/releases/README.md
RUN useradd --create-home --uid 10001 connector && chown -R connector /app
USER connector
CMD ["sh", "-c", "python3 studio/connector/server.py --host 0.0.0.0 --port ${PORT:-8787}"]
