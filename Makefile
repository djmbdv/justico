.PHONY: install-backend install-frontend db-up db-down dev-backend dev-frontend

install-backend:
	cd backend && pip install -r requirements.txt

install-frontend:
	cd frontend && npm install

install: install-backend install-frontend

db-up:
	docker-compose up -d

db-down:
	docker-compose down

dev-backend:
	cd backend && uvicorn app.main:app --reload

dev-frontend:
	cd frontend && npm run dev

dev:
	make -j 2 dev-backend dev-frontend
