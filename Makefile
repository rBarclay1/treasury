.PHONY: backend-install backend-run frontend-run test

backend-install:
	python -m pip install -r backend/requirements.txt

backend-run:
	uvicorn backend.api:app --reload

frontend-run:
	cd frontend && npm run dev

test:
	pytest backend/tests
