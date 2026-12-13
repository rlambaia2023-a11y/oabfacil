# OAB Fácil

Mentoria completa para o Exame de Ordem (OAB/FGV), feita a partir da base do MENTORIA TEGO.

## O que tem
- **1ª fase** — as 20 matérias na ordem e no peso da prova (80 questões): resumos por tópico, treino com correção na hora
  e fundamento legal, simulado por matéria, simulado misto e simulado completo (80 questões, 5 h, cronômetro no servidor).
- **2ª fase** — as 7 áreas (Administrativo, Civil, Constitucional, Empresarial, Penal, Trabalho, Tributário):
  peças (5,0) e discursivas (1,25) com espelho, correção pela IA item a item e revisão do mentor; simulado completo
  (1 peça + 4 questões, 5 h, aprovação com 6,0).
- Banco de questões para professores (importar provas da FGV em texto, gerar com IA, revisar), turmas com código,
  fila de correções do mentor, mentoria ao vivo (Jitsi/Meet), histórico com projeção de acertos, plano semanal,
  tira-dúvidas jurídico com IA, painel admin e backup.

## Stack
Frontend Next.js (Vercel) · Backend FastAPI (Railway) · PostgreSQL (Railway).

## Variáveis do backend
`DATABASE_URL`, `JWT_SECRET`, `MASTER_EMAIL`, `MASTER_SENHA`, `FRONTEND_URL`, `GOOGLE_API_KEY` e/ou `ANTHROPIC_API_KEY`
(IA), `BREVO_API_KEY` (e-mails), `WEBAUTHN_RP_ID`, `WEBAUTHN_ORIGIN`.

## Rodar localmente
```bash
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
cd frontend && npm install && BACKEND_URL=http://localhost:8000 npm run dev
```
Teste ponta a ponta (Postgres local): `python backend/tests/e2e_oab.py`.
