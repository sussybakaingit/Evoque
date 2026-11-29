.PHONY: setup dev api worker frontend health

setup:
	./scripts/setup.sh

dev:
	./scripts/dev.sh

api:
	cd backend && . .venv/bin/activate && uvicorn main:app --host 127.0.0.1 --port 8000 --reload

worker:
	cd backend && . .venv/bin/activate && celery -A worker worker --loglevel=info

frontend:
	cd frontend && npm run dev

health:
	curl -s http://127.0.0.1:8000/api/v1/health | python3 -m json.tool
