# OAB Fácil — instruções para o Claude Code

Mentoria para o Exame de Ordem (OAB/FGV). Dono: Harrison Costa. Comunicação e interface sempre em português (pt-BR).

## Stack e onde fica cada coisa

- `frontend/` — Next.js + React + Tailwind, publicado na Vercel (https://oabfacil-mentoria.vercel.app). Páginas em `frontend/src/app/`, componentes em `frontend/src/components/`, utilidades em `frontend/src/lib/`.
- `backend/` — FastAPI + PostgreSQL, publicado na Railway. Entrada em `backend/app/main.py`, rotas em `backend/app/api/`, modelos em `backend/app/models/`, regras em `backend/app/services/`, testes em `backend/tests/`.
- Push na branch `main` publica sozinho: Vercel (frontend) e Railway (backend). Só faça push com a tarefa testada.

## Regras que não mudam

- **IA do produto é só Gemini** (Google), nunca OpenAI. Chave em `GOOGLE_API_KEY` nas variáveis da Railway; nunca cole chave, senha ou token no código ou no chat.
- Tira-dúvidas: só marcar resposta como conferida com fontes reais retornadas pela busca, priorizando fontes oficiais (Planalto primeiro, com selo "oficial"). Sem fonte, mostrar o aviso de não conferida. Nunca inventar fonte, lei ou gabarito.
- Questões e gabaritos: transcrever sem alterar nada (NÃO, EXCETO, INCORRETA, números). Sem gabarito oficial, dizer que é resolução própria.
- Nada de nova exposição pública, gasto ou serviço pago sem aprovação do Harrison.

## Como trabalhar gastando pouco crédito

- Uma tarefa por sessão, descrita em uma frase. Terminou, encerre a sessão; assunto novo, sessão nova.
- Antes de executar mudança grande, apresente o plano curto e espere aprovação.
- Leia só os arquivos da tarefa. Não varra o repositório inteiro para se localizar; se não souber onde algo fica, pergunte ou use busca pontual por nome.
- Não releia arquivo que já está no contexto da sessão.
- Implemente e teste na mesma tarefa. Comandos:
  - Backend: `cd backend && python -m pytest tests/ -x -q` (ou o teste específico da área alterada)
  - Frontend: `cd frontend && npm run build`
  - Ponta a ponta (Postgres local): `python backend/tests/e2e_oab.py`
- Commit pequeno e descritivo ao fim de cada tarefa aprovada, em português.
- Se algo falhar duas vezes do mesmo jeito, pare e relate o erro em vez de insistir em tentativas caras.

## Estado em 16/12/2026

- Fase 0 do plano de implementação concluída; Raio-X, Flashcards, Lei em Questão e Timer no ar; Tira-dúvidas com fontes oficiais priorizadas.
- Pendente: teste de backup por e-mail, início da Fase 1 (primeiro exame oficial FGV no banco, hoje são 80 questões autorais) e decisões do Harrison sobre venda ao público, tamanho do acervo, comentários, ranking e área da 2ª fase.
- Plano completo em `~/workspace/oabfacil/plano-implementacao-oab-facil.md` (fora deste repositório).
