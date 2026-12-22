// Regressão: cadastro concluído volta já ao login aguardando aprovação do master.
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../src/app/login/page.tsx', import.meta.url), 'utf8');
assert(!src.includes('Ir para o login'), 'tela parada de sucesso não pode voltar');
assert(!src.includes('cSucesso'), 'estado da tela parada removido');
assert(src.includes('voltarAoLogin(confEmail'), 'confirmar código volta ao login');
assert(src.includes('aguardando aprovação do administrador master'), 'aviso de aprovação presente');
assert(src.includes("setTab('entrar')"), 'volta para a aba Entrar');
assert(src.includes("setSenha('')"), 'senha limpa ao voltar');
console.log('login-cadastro: 6 verificações ok');
