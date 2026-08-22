# Assumes: backend's venv is activated (pip install -r backend/requirements.txt)
# and frontend's node_modules are installed (npm install --prefix frontend).
.PHONY: dev test migrate seed train

dev:
	docker compose up

test:
	python -m pytest backend collector -q
	npm run test --prefix frontend

migrate:
	cd backend && python -m alembic upgrade head

seed:
	python scripts/seed_dev_data.py

train:
	python ml/training/train_random_forest.py
	python ml/training/train_isolation_forest.py
