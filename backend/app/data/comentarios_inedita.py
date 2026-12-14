"""
Comentário de cada alternativa das 80 questões inéditas do banco inicial (questoes_1.json e questoes_2.json,
nessa ordem). Gerado uma vez e gravado nos JSONs pelo script tools/aplicar_comentarios.py.
Tom: um colega explicando para outro, direto ao ponto, com o artigo que decide.
"""

C = [
# 0 ética — prescrição disciplinar (D)
["Mistura as coisas: o prazo de 5 anos não depende de ação penal nenhuma. O processo disciplinar corre independente do criminal.",
 "Dez anos não aparece no art. 43. Quem marca essa costuma confundir com o prazo geral do Código Civil.",
 "Três anos existe, mas é a prescrição intercorrente (processo parado aguardando despacho ou julgamento, art. 43, §1º), não a da pretensão punitiva.",
 "É a literalidade do art. 43: cinco anos, contados da constatação oficial do fato, e não do dia em que ele aconteceu."],
# 1 ética — escrivã de polícia (C)
["Errada porque incompatibilidade é proibição total (art. 28, caput). Não existe a exceção da causa própria.",
 "Isso é impedimento (art. 30, I), que vale para servidor comum. Cargo ligado à atividade policial gera incompatibilidade, que é mais grave.",
 "Certa. O art. 28, V, alcança ocupantes de cargos vinculados direta ou indiretamente à atividade policial de qualquer natureza. Escrivã entra aí, e incompatível não advoga nem em causa própria.",
 "O inciso V não fala só em delegado: fala em atividade policial de qualquer natureza."],
# 2 ética — honorários do advogado empregado (B)
["O Estatuto não condiciona nada a cláusula contratual. O direito decorre da lei (arts. 21 e 23).",
 "Certa. Quando o empregador é parte, os honorários de sucumbência são dos advogados empregados (art. 21), e a regra geral do art. 23 diz que sucumbência pertence ao advogado.",
 "Divisão com o empregador só existe quando ele é uma sociedade de advogados, e na forma do acordo entre eles (art. 21, parágrafo único). Empresa comum não entra nisso.",
 "O salário remunera o trabalho; a sucumbência é verba à parte, paga pelo vencido, e pertence ao advogado. Receber salário não muda isso."],
# 3 ética — marketing no Instagram (A)
["Certa. O Provimento 205/2021 libera o marketing jurídico de conteúdo nas redes, desde que informativo e sóbrio, sem captação de clientela nem mercantilização.",
 "Nada proíbe perfil profissional em rede social. O Provimento 205 regula justamente como usar.",
 "Divulgar preço e promoção de consulta é mercantilização, vedada pelo Provimento 205 e pelo Código de Ética.",
 "Prometer resultado é vedado sempre. Não citar o nome do cliente não salva a publicação."],
# 4 ética — substabelecimento com reserva (D)
["É o contrário: o substabelecido com reserva não cobra sem a intervenção de quem substabeleceu. O ajuste é com Hugo.",
 "Ter reserva de poderes não tira o direito aos honorários; só define com quem ele acerta (o substabelecente).",
 "O Tribunal de Ética não fixa honorário de substabelecido. A regra é ajuste prévio entre os dois advogados.",
 "Certa. Art. 26, §2º, do CED: o substabelecido com reserva ajusta antecipadamente os honorários com o substabelecente."],
# 5 ética — renúncia ao mandato (C)
["A renúncia não depende de homologação, e o advogado não fica até a sentença. Fica só pelos 10 dias do art. 5º, §3º.",
 "O prazo é de 10 dias, não 30.",
 "Certa. Pelo art. 5º, §3º, do EAOAB (e art. 112, §1º, do CPC), ele segue representando a cliente nos 10 dias seguintes à notificação, salvo se for substituído antes.",
 "Os efeitos não são imediatos: há os 10 dias de representação obrigatória para não deixar a parte desamparada."],
# 6 ética — sociedade unipessoal + sociedade de advogados (B)
["A lei não abre essa exceção de 'não atender os mesmos clientes'. A vedação é objetiva.",
 "Certa. O art. 15, §4º, proíbe integrar ao mesmo tempo uma sociedade de advogados e uma unipessoal com sede ou filial na área do mesmo Conselho Seccional. Salvador e Feira são ambas da Seccional da Bahia.",
 "O critério é a área do Conselho Seccional (o estado), não o município.",
 "Nome igual ou diferente não importa. O problema é a sobreposição dentro da mesma Seccional."],
# 7 ética — exame de inquérito sem procuração (A)
["Certa. O art. 7º, XIV, garante ao advogado, mesmo sem procuração, examinar autos de investigação findos ou em andamento, copiar peças e tomar apontamentos. Procuração só para autos sigilosos (§10).",
 "Não precisa de autorização judicial: é prerrogativa do advogado direto na lei.",
 "O inciso XIV fala em investigações 'findas ou em andamento'. Não precisa esperar terminar.",
 "A procuração só é exigida quando os autos estão sob sigilo (art. 7º, §10), e o enunciado diz que não estão."],
# 8 filosofia — Grundnorm (D)
["Costume é fonte de direito positivo. A norma fundamental de Kelsen não é um fato social, é um pressuposto lógico.",
 "Kelsen é positivista e rejeita o direito natural. A Grundnorm não vem da razão nem da moral.",
 "A Constituição é norma posta pelo constituinte. A norma fundamental é justamente o que fundamenta a validade dessa primeira Constituição.",
 "Certa. A norma fundamental é pressuposta, não posta: o jurista a supõe para dar validade à primeira Constituição e, a partir dela, a todo o ordenamento."],
# 9 filosofia — regra de reconhecimento (C)
["Ordem do soberano habitualmente obedecida é a teoria de Austin, que Hart critica no começo do livro.",
 "Princípio moral em caso difícil é tese de Dworkin, crítico de Hart.",
 "Certa. Para Hart, a regra de reconhecimento é secundária: dá os critérios para identificar quais regras primárias pertencem ao sistema.",
 "Regra que impõe dever ao cidadão é primária. A de reconhecimento é secundária, porque trata das próprias regras."],
# 10 constitucional — MS coletivo por sindicato (B)
["O STF entende que o requisito de um ano de funcionamento só alcança as associações, não os sindicatos.",
 "Certa. O art. 5º, LXX, b, exige funcionamento há pelo menos um ano apenas das associações, segundo o STF. Sindicato registrado há seis meses já pode impetrar.",
 "Sindicato está expressamente no art. 5º, LXX, b, entre os legitimados ao MS coletivo.",
 "Não precisa de autorização dos filiados: Súmula 629 do STF."],
# 11 constitucional — ADI por Conselho Seccional (A)
["Certa. O art. 103, VII, da CF dá legitimidade ao Conselho Federal da OAB. O Seccional não está no rol do STF.",
 "Advogado inscrito não é legitimado. O rol do art. 103 é taxativo.",
 "Nem contra lei estadual o Seccional propõe ADI no STF: ele simplesmente não está no art. 103.",
 "Quem é legitimado universal é o Conselho Federal, não o Seccional."],
# 12 constitucional — nacionalidade (D)
["Naturalização é outro caminho. Filho de mãe brasileira nascido no exterior pode ser nato, pela opção do art. 12, I, c.",
 "Não é automático: sem registro em repartição brasileira, ele precisa morar no Brasil e optar depois da maioridade.",
 "A falta de registro não fecha a porta: a segunda hipótese do art. 12, I, c, é justamente residir no Brasil e optar.",
 "Certa. Art. 12, I, c: nascido no estrangeiro de mãe brasileira, sem registro, é nato se vier a residir no Brasil e optar, a qualquer tempo, depois da maioridade."],
# 13 constitucional — MP em direito penal (C)
["Relevância e urgência não bastam: há matérias vedadas à MP mesmo com elas, e direito penal é uma (art. 62, §1º, I, b).",
 "A vedação vale para qualquer norma penal, seja a pena de reclusão, seja de detenção.",
 "Certa. O art. 62, §1º, I, b, proíbe medida provisória sobre direito penal, processual penal e processual civil.",
 "Aprovação posterior não convalida a MP sobre matéria vedada. O vício é de origem."],
# 14 constitucional — lei estadual penal (B)
["Segurança pública não autoriza o estado a criar crime. Definir crime é direito penal, competência privativa da União.",
 "Certa. Compete privativamente à União legislar sobre direito penal (art. 22, I). O estado só poderia tratar de questão específica com lei complementar federal autorizando (art. 22, parágrafo único).",
 "Proteção à infância é competência concorrente (art. 24, XV), mas isso não inclui criar tipo penal.",
 "O tamanho da pena é irrelevante: o vício é de competência."],
# 15 constitucional — habeas data sem pedido administrativo (A)
["Certa. A inicial precisa vir com prova da recusa ou do decurso de mais de 10 dias sem decisão (art. 8º, parágrafo único, da Lei 9.507/97). Sem isso falta interesse de agir (Súmula 2 do STJ).",
 "O acesso ao Judiciário não dispensa o requisito legal: sem resistência da administração, não há lide.",
 "Cabe contra entidades governamentais ou de caráter público (art. 5º, LXXII, a), não só privadas.",
 "Serve para conhecer informações (alínea a) e também para retificar (alínea b)."],
# 16 eleitoral — idade de governador (D)
["Vice-governador tem a mesma idade mínima de 30 anos.",
 "35 anos é para Presidente, Vice-Presidente e Senador. Governador é 30 (art. 14, §3º, VI, b).",
 "A idade é verificada na posse; só a de 18 anos (vereador) é aferida na data-limite do registro (art. 11, §2º, da Lei 9.504/97).",
 "Certa. Governador exige 30 anos, aferidos na data da posse. Como Joana terá 30 antes da posse, pode concorrer."],
# 17 eleitoral — inelegibilidade reflexa (C)
["A inelegibilidade reflexa alcança parentes consanguíneos ou afins até o segundo grau. Irmão é colateral de segundo grau.",
 "Não depende de o prefeito tentar reeleição. Basta o parentesco e o mesmo território de jurisdição.",
 "Certa. Art. 14, §7º: são inelegíveis no território de jurisdição do titular o cônjuge e os parentes até o segundo grau, salvo se já titulares de mandato e candidatos à reeleição.",
 "O §7º não se limita a cargos do Executivo: vereador no mesmo município também é alcançado."],
# 18 direitos humanos — status de tratado (B)
["Lei complementar não tem nada a ver com tratado de direitos humanos. O STF fala em supralegalidade.",
 "Certa. Tratado de direitos humanos que não passou pelo rito do art. 5º, §3º, tem status supralegal (RE 466.343), acima da lei e abaixo da Constituição.",
 "Status de lei ordinária vale para os tratados comuns, que não são de direitos humanos.",
 "Equivalência a emenda só para os aprovados em dois turnos, por três quintos, em cada Casa (art. 5º, §3º)."],
# 19 direitos humanos — acesso à Corte IDH (A)
["Certa. Pessoa física peticiona à Comissão (art. 44 da Convenção). Só Estados-Partes e a Comissão submetem casos à Corte (art. 61).",
 "O MPF não tem esse papel no sistema interamericano.",
 "A Corte Internacional de Justiça é da ONU e julga Estados, não petições de indivíduos.",
 "O indivíduo não tem acesso direto à Corte Interamericana. Passa antes pela Comissão."],
# 20 internacional — homologação de sentença estrangeira (D)
["Até a EC 45/2004 era o STF. Hoje a competência é do STJ.",
 "Juízo de família não homologa sentença estrangeira.",
 "O juiz federal executa a sentença depois de homologada (art. 109, X), mas não homologa.",
 "Certa. Art. 105, I, i, da CF: compete ao STJ homologar sentença estrangeira. Divórcio litigioso com partilha precisa passar por lá."],
# 21 internacional — LINDB, capacidade (C)
["A LINDB não adota o critério da lei mais favorável para capacidade.",
 "O Brasil abandonou o critério da nacionalidade e adota o do domicílio (art. 7º).",
 "Certa. Art. 7º da LINDB: a lei do país de domicílio rege começo e fim da personalidade, nome, capacidade e direitos de família.",
 "Lugar da celebração é critério para obrigações (art. 9º), não para capacidade."],
# 22 financeiro — princípio da exclusividade (B)
["A LOA não pode tratar de 'qualquer matéria financeira'. Só previsão de receita e fixação de despesa, com as ressalvas do art. 165, §8º.",
 "Certa. Pelo princípio da exclusividade (art. 165, §8º), a LOA não pode ter dispositivo estranho a receita e despesa. Regime de servidor é matéria estranha.",
 "O vício aqui é de exclusividade, não de anualidade.",
 "Quórum não convalida matéria estranha ao orçamento."],
# 23 financeiro — precatório alimentar de idoso (A)
["Certa. O art. 100, §2º, dá preferência aos débitos alimentares de titulares com 60 anos ou mais, até o triplo do valor da RPV. O restante segue a fila.",
 "Doença grave é uma das hipóteses, não a única. A idade de 60 anos já basta.",
 "Não recebe tudo de imediato: a preferência tem teto (triplo da RPV).",
 "Há preferência sim, prevista no próprio art. 100, §§1º e 2º."],
# 24 tributário — anterioridade do IR (D)
["IR é exceção à noventena, então não precisa esperar 90 dias.",
 "O IR não é exceção às duas: respeita a anterioridade do exercício.",
 "Exigir as duas anterioridades seria a regra geral, mas o IR está nas exceções da noventena (art. 150, §1º).",
 "Certa. O IR respeita a anterioridade do exercício e é exceção à nonagesimal. Lei de 20 de dezembro vale a partir de 1º de janeiro."],
# 25 tributário — imunidade do e-reader (C)
["O STF ampliou: a imunidade não se restringe ao papel e alcança o livro eletrônico.",
 "Tablet e celular são multifuncionais e ficam de fora. A imunidade só pega suporte exclusivo para leitura.",
 "Certa. No RE 330.817 (Tema 593) e na Súmula Vinculante 57, o STF estendeu a imunidade ao livro eletrônico e aos suportes exclusivamente usados para fixá-lo, como os e-readers.",
 "O STF decidiu exatamente o contrário: livro digital é imune."],
# 26 tributário — decadência sem declaração nem pagamento (B)
["O art. 150, §4º, só vale quando há pagamento antecipado a homologar, e aqui não houve.",
 "Certa. Sem declaração e sem pagamento não há o que homologar, então o prazo segue o art. 173, I (Súmula 555 do STJ).",
 "A ciência do Fisco não é marco de contagem previsto no CTN.",
 "Inscrição em dívida ativa vem depois do lançamento, e a decadência é anterior a isso."],
# 27 tributário — redirecionamento por dissolução irregular (A)
["Certa. Súmula 435 do STJ: presume-se dissolvida irregularmente a empresa que deixa o domicílio fiscal sem comunicar, o que legitima redirecionar ao sócio-gerente (art. 135, III, do CTN).",
 "O redirecionamento é possível quando há infração à lei, como a dissolução irregular.",
 "Mero inadimplemento não basta: Súmula 430 do STJ.",
 "Não há exigência de condenação criminal no art. 135 do CTN."],
# 28 tributário — suspensão da exigibilidade (D)
["Remissão é perdão da dívida: extingue o crédito (art. 156, IV).",
 "Compensação também extingue (art. 156, II).",
 "Isenção exclui o crédito (art. 175, I), nem chega a suspender.",
 "Certa. O depósito do montante integral suspende a exigibilidade (art. 151, II)."],
# 29 administrativo — ação contra o servidor (C)
["Não há litisconsórcio necessário. Pelo Tema 940, o servidor nem pode ser réu direto da vítima.",
 "A responsabilidade do Estado é objetiva (art. 37, §6º), Bruno não precisa provar culpa.",
 "Certa. No Tema 940, o STF fixou a dupla garantia: a vítima processa o Estado, que depois tem regresso contra o agente em caso de dolo ou culpa.",
 "O STF afastou essa escolha: a ação é contra o Estado."],
# 30 administrativo — diálogo competitivo (B)
["Convite deixou de existir na Lei 14.133.",
 "Certa. O diálogo competitivo (art. 6º, XLII, e art. 32) serve para contratar solução inovadora, com diálogos com licitantes pré-selecionados antes das propostas finais.",
 "Tomada de preços também foi extinta na Lei 14.133.",
 "Concurso é para escolha de trabalho técnico, científico ou artístico, com prêmio. Não tem fase de diálogo."],
# 31 administrativo — improbidade culposa (A)
["Certa. Depois da Lei 14.230/2021, só conduta dolosa é ato de improbidade (art. 1º, §§1º e 2º). A culposa saiu da lei.",
 "Improbidade culposa foi extinta. Ele pode responder no civil ou no disciplinar, mas não por improbidade.",
 "Não existe a 'improbidade só com multa' para conduta culposa.",
 "Nem a culpa grave sobreviveu: o art. 10 também passou a exigir dolo."],
# 32 administrativo — decadência para anular (D)
["A Administração pode anular por autotutela, sem ir ao Judiciário (Súmula 473 do STF). O problema aqui é o prazo.",
 "Para atos favoráveis ao administrado, há prazo: 5 anos, salvo má-fé (art. 54).",
 "Ato ilegal se anula; revogação é para ato válido inconveniente e não retroage.",
 "Certa. Pelo art. 54 da Lei 9.784/99, o direito de anular ato favorável decai em 5 anos, salvo má-fé. Já se passaram seis e a servidora estava de boa-fé."],
# 33 administrativo — estabilidade (C)
["A avaliação especial de desempenho é condição (art. 41, §4º), não dá para dispensar.",
 "Dois anos era a regra antes da EC 19/1998. Hoje são três.",
 "Certa. Art. 41: estabilidade após três anos de efetivo exercício, com avaliação especial de desempenho por comissão (§4º).",
 "A posse não gera estabilidade; ela começa o estágio probatório."],
# 34 ambiental — obrigação propter rem (B)
["A reparação do dano ambiental é imprescritível (Tema 999 do STF). Não há corte de 5 anos.",
 "Certa. Súmula 623 do STJ: a obrigação ambiental é propter rem e pode ser cobrada do proprietário atual ou dos anteriores, à escolha do credor.",
 "A responsabilidade civil ambiental é objetiva (art. 14, §1º, da Lei 6.938/81). Não depende de culpa.",
 "A obrigação acompanha o imóvel, então também alcança Roberto, o dono atual."],
# 35 ambiental — licenciamento por um único ente (A)
["Certa. Art. 13 da LC 140/2011: o empreendimento é licenciado por um único ente federativo. Os outros podem se manifestar, sem vincular.",
 "Licença tripla é exatamente o que a LC 140 quis acabar.",
 "A União licencia só o que está no art. 7º. Impacto local é do município (art. 9º, XIV).",
 "A licença municipal vale por si. O estado pode opinar, mas não confirmar nem anular."],
# 36 civil — prescrição da reparação civil (D)
["Um ano é para casos específicos do art. 206, §1º (como hospedeiro e segurado), não para reparação civil.",
 "Cinco anos é o prazo do CDC para fato do produto (art. 27), e aqui não há relação de consumo.",
 "Dez anos é o prazo geral (art. 205), que só vale quando a lei não fixa prazo menor.",
 "Certa. Art. 206, §3º, V, do CC: a pretensão de reparação civil prescreve em três anos."],
# 37 civil — incapacidade absoluta (C)
["Depois do Estatuto da Pessoa com Deficiência, deficiência não gera incapacidade (art. 6º da Lei 13.146).",
 "Pródigo é relativamente incapaz (art. 4º, IV).",
 "Certa. Hoje o art. 3º do CC só lista os menores de 16 anos como absolutamente incapazes.",
 "Ébrio habitual é relativamente incapaz (art. 4º, II)."],
# 38 civil — regime da união estável (B)
["Separação total só se houver contrato escrito ou nos casos de separação obrigatória.",
 "Certa. Art. 1.725 do CC: sem contrato escrito, aplica-se à união estável, no que couber, a comunhão parcial.",
 "Comunhão universal exige escolha expressa.",
 "Existe sim regime de bens na união estável: o art. 1.725 manda aplicar a comunhão parcial."],
# 39 civil — usucapião especial urbana (A)
["Certa. Área urbana de até 250 m², cinco anos de posse mansa e ininterrupta, moradia da família e não ter outro imóvel (art. 183 da CF; art. 1.240 do CC). Sônia preenche tudo.",
 "Quinze anos é a usucapião extraordinária (art. 1.238). A especial urbana pede cinco.",
 "A especial urbana não exige justo título nem boa-fé.",
 "O limite é 250 m², não 125. Os 200 m² de Sônia cabem."],
# 40 civil — sucessão do cônjuge na comunhão parcial (D)
["Ela não concorre sobre todos os bens: na comunhão parcial, a concorrência é só sobre os particulares (art. 1.829, I; REsp 1.368.123).",
 "Ela recebe a meação, que é dela por direito próprio.",
 "Cônjuge com descendentes não fica com tudo.",
 "Certa. Sem bens particulares não há concorrência: Lia fica com a meação, e a outra metade, que é a herança, vai para os filhos."],
# 41 civil — responsabilidade dos pais (C)
["Incapaz pode até responder, de forma subsidiária e equitativa (art. 928), e os pais respondem por ele.",
 "A responsabilidade dos pais é objetiva (art. 933). Não precisa provar falha de vigilância.",
 "Certa. Art. 932, I, com art. 933: os pais respondem pelos filhos menores sob sua autoridade e companhia, ainda que sem culpa.",
 "O menor só responde subsidiariamente, se os pais não tiverem obrigação ou meios (art. 928)."],
# 42 ECA — internação (B)
["Não há prazo mínimo de dois anos, e a reavaliação é no máximo a cada seis meses, não anual.",
 "Certa. Art. 121 do ECA: sem prazo determinado, reavaliação no máximo a cada seis meses e máximo de três anos.",
 "A sentença não fixa prazo, e o máximo é três anos.",
 "A liberação é compulsória aos 21 anos (art. 121, §5º), não aos 25."],
# 43 ECA — adoção por avós (A)
["Certa. Art. 42, §1º, do ECA: ascendentes e irmãos não podem adotar. Os avós podem pedir guarda ou tutela (art. 28).",
 "A concordância do MP não afasta uma proibição legal.",
 "O problema não é ser casal idoso: é ser ascendente.",
 "Ser parente próximo não autoriza a adoção quando o parente é ascendente."],
# 44 consumidor — direito de arrependimento (D)
["O direito de arrependimento do art. 49 não depende de defeito.",
 "O prazo é de 7 dias e não há multa: o consumidor recebe de volta o que pagou.",
 "A lei garante desistir e receber o dinheiro, não só trocar.",
 "Certa. Art. 49 do CDC: compra fora do estabelecimento (internet, app) permite desistir em 7 dias da assinatura ou do recebimento, com devolução dos valores."],
# 45 consumidor — vício aparente (C)
["Trinta dias é para produto não durável. Geladeira é durável.",
 "Contar de quando o vício aparece vale para o vício oculto (art. 26, §3º).",
 "Certa. Art. 26, II e §1º: 90 dias para produto durável, contados da entrega efetiva.",
 "Cinco anos é a prescrição do fato do produto (art. 27), quando há dano. Aqui é vício."],
# 46 empresarial — responsabilidade na limitada (B)
["Na limitada, a regra é responsabilidade limitada ao valor das quotas, não subsidiária ilimitada.",
 "Certa. Art. 1.052 do CC: cada sócio responde pelo valor de suas quotas, mas todos respondem solidariamente pela integralização do capital.",
 "Responsabilidade ilimitada é da sociedade em nome coletivo, não da limitada.",
 "Ana responde sim, de forma solidária, pela parte que Beto não integralizou."],
# 47 empresarial — prazos do cheque (A)
["Certa. Art. 33 da Lei do Cheque: 30 dias para apresentar cheque da mesma praça. Art. 59: execução em 6 meses, contados do fim do prazo de apresentação.",
 "Sessenta dias é para cheque de outra praça, e a execução não prescreve em 3 anos.",
 "O prazo de apresentação está certo, mas a execução prescreve em 6 meses, não em 1 ano.",
 "Há prazo de apresentação, e a execução não chega a 5 anos. Cinco anos é a monitória de cheque sem força executiva (Súmula 503 do STJ)."],
# 48 empresarial — recuperação judicial com 1 ano e meio (D)
["Há tempo mínimo: mais de dois anos de atividade regular (art. 48).",
 "A recuperação extrajudicial exige os mesmos requisitos do art. 48 (art. 161), então também não serve.",
 "O prazo é de mais de dois anos, não cinco.",
 "Certa. Art. 48: só pede recuperação judicial quem exerce regularmente a atividade há mais de dois anos. Um ano e meio não basta."],
# 49 empresarial — classificação dos créditos na falência (C)
["Quirografário vem no fim da fila (art. 83, VI).",
 "Tributário vem depois dos trabalhistas e dos com garantia real (art. 83, III).",
 "Certa. Art. 83, I: primeiro os trabalhistas, até 150 salários mínimos por credor, e os de acidente de trabalho.",
 "Garantia real é o segundo grupo (art. 83, II), depois dos trabalhistas."],
# 50 processo civil — prazo da contestação (B)
["O prazo é de 15 dias, contados em dias úteis.",
 "Certa. Art. 335, I, com art. 219: 15 dias úteis contados da audiência de conciliação ou mediação sem acordo.",
 "Trinta dias não é o prazo da contestação no procedimento comum.",
 "Os prazos do CPC correm em dias úteis, e o marco aqui é a audiência, não a juntada do mandado."],
# 51 processo civil — efeitos da apelação (A)
["Certa. Art. 1.012, §1º, V: a sentença que confirma, concede ou revoga tutela provisória produz efeitos logo após publicada.",
 "Efeito suspensivo não depende de caução: o apelante pede ao tribunal, provando os requisitos (§4º).",
 "A regra é o efeito suspensivo, mas o §1º traz exceções, e a tutela provisória é uma delas.",
 "A apelação tem efeito suspensivo como regra no CPC de 2015 (art. 1.012, caput)."],
# 52 processo civil — agravo sobre competência (D)
["O STJ fixou que o rol é de taxatividade mitigada (Tema 988). Existe exceção.",
 "O STJ resolveu pela via do agravo justamente para não abrir espaço a mandado de segurança.",
 "Agravo interno é contra decisão monocrática de relator no tribunal, não contra decisão do juiz de primeiro grau.",
 "Certa. Tema 988 do STJ: cabe agravo de instrumento fora do rol do art. 1.015 quando a urgência torna inútil discutir a questão só na apelação. Competência é o exemplo clássico."],
# 53 processo civil — estabilização da tutela antecedente (C)
["Sem recurso do réu, o processo é extinto (art. 304, §1º). Não segue até a sentença de mérito.",
 "A tutela não perde eficácia: ela se estabiliza.",
 "Certa. Art. 304: sem recurso, a tutela antecipada antecedente fica estável, o processo é extinto e qualquer parte pode propor ação para revê-la em até dois anos.",
 "Estabilidade não é coisa julgada (art. 304, §6º)."],
# 54 processo civil — embargos de declaração (B)
["Os embargos interrompem, não suspendem: o prazo volta inteiro.",
 "Certa. Art. 1.026: os embargos de declaração interrompem o prazo para outros recursos.",
 "A interrupção vale para as duas partes, não só para quem embargou.",
 "Os embargos afetam o prazo, sim. Interrompem."],
# 55 processo civil — multa do art. 523 (A)
["Certa. Art. 523, §1º: sem pagamento voluntário em 15 dias, o débito ganha multa de 10% e honorários de 10%.",
 "Multa diária (astreinte) é para obrigação de fazer ou não fazer, não para pagar quantia.",
 "Prisão civil só existe para dívida de alimentos.",
 "A multa é de 10%, e os honorários de 10% são acréscimo separado."],
# 56 penal — legítima defesa (D)
["Estado de necessidade pressupõe perigo atual não provocado por agressão humana injusta. Aqui houve agressão.",
 "Estrito cumprimento de dever legal é para quem age por dever imposto em lei, como o policial.",
 "Exercício regular de direito não descreve a reação a uma agressão.",
 "Certa. Art. 25 do CP: Jorge repeliu injusta agressão atual, usando moderadamente o meio necessário, e parou quando a agressão cessou."],
# 57 penal — arrependimento eficaz (C)
["O homicídio não se consumou: o marido sobreviveu.",
 "Ela responde pelos atos já praticados. As lesões causadas pelo veneno são crime.",
 "Certa. Art. 15 do CP: depois de esgotar a execução, ela impediu o resultado. Responde só pelo que já fez, no caso as lesões.",
 "Não há tentativa porque o resultado não ocorreu por vontade dela, não por circunstância alheia."],
# 58 penal — arrependimento posterior (B)
["Restituir a coisa não extingue a punibilidade no furto.",
 "Certa. Art. 16 do CP: crime sem violência ou grave ameaça, coisa restituída voluntariamente antes do recebimento da denúncia, pena reduzida de um a dois terços.",
 "O fato de o crime estar consumado é justamente o pressuposto do arrependimento posterior.",
 "A atenuante do art. 65, III, b, vale para a reparação depois do recebimento da denúncia. Aqui foi antes."],
# 59 penal — furto privilegiado (A)
["Certa. Art. 155, §2º: réu primário e coisa de pequeno valor permitem substituir a reclusão por detenção, reduzir de um a dois terços ou aplicar só multa.",
 "A Súmula 511 do STJ admite o privilégio no furto qualificado quando a qualificadora é objetiva.",
 "A redução é de um a dois terços, não de um sexto.",
 "O privilégio reduz ou substitui a pena, mas não gera absolvição."],
# 60 penal — redução da prescrição pela idade (D)
["Maior de 70 anos na sentença é a outra hipótese do art. 115. Menor de 21 na data do fato também conta.",
 "A redução vale para todas as espécies de prescrição.",
 "A redução é de metade, não de um terço.",
 "Certa. Art. 115 do CP: prazos de prescrição caem pela metade quando o agente tinha menos de 21 anos na data do crime."],
# 61 penal — concurso formal (C)
["Duas vítimas lesionadas são dois crimes, não um só.",
 "Crime continuado exige várias ações. Aqui houve uma manobra só.",
 "Certa. Art. 70 do CP: uma só ação gerou dois crimes, e por ser culposo não há desígnios autônomos. Aplica-se a pena mais grave, aumentada de um sexto até metade.",
 "Concurso material exige mais de uma ação."],
# 62 processo penal — preventiva de ofício (B)
["Fundamento na ordem pública não supre a falta de requerimento. O juiz não pode agir de ofício.",
 "Certa. Depois da Lei 13.964/2019, o art. 311 só admite preventiva a requerimento do MP, do querelante ou do assistente, ou por representação da autoridade policial.",
 "A possibilidade de decretar de ofício durante a ação penal foi retirada do texto pelo Pacote Anticrime.",
 "A vedação não tem nada a ver com a pena. Vale para qualquer crime."],
# 63 processo penal — ANPP (A)
["Certa. Art. 28-A do CPP: confissão formal e circunstanciada, sem violência ou grave ameaça e pena mínima menor que quatro anos. O estelionato tem mínima de 1 ano.",
 "O ANPP vale para crimes, não só contravenções.",
 "O critério é a pena mínima, não a máxima.",
 "O ANPP é anterior à denúncia: evita a ação penal."],
# 64 processo penal — decadência da queixa (D)
["Calúnia é crime de ação privada (art. 145 do CP), então há prazo.",
 "O prazo é de seis meses, contados de quando se soube quem é o autor.",
 "Um ano não é o prazo da queixa, e o marco não é o fato.",
 "Certa. Art. 38 do CPP e art. 103 do CP: seis meses, contados do dia em que a vítima soube quem é o autor."],
# 65 processo penal — recurso contra a pronúncia (C)
["Agravo em execução é para decisões do juiz da execução penal.",
 "Apelação cabe contra impronúncia e absolvição sumária (art. 416), não contra a pronúncia.",
 "Certa. Art. 581, IV, do CPP: cabe recurso em sentido estrito da decisão que pronuncia o réu.",
 "Embargos infringentes são contra acórdão não unânime de segundo grau."],
# 66 processo penal — prazo da apelação (B)
["Quinze dias é o prazo do CPC, não do CPP.",
 "Certa. Apelação em 5 dias (art. 593) e razões em 8 dias (art. 600).",
 "Dez dias, com razões na petição, é o Juizado Especial Criminal (art. 82, §1º, da Lei 9.099/95).",
 "Os prazos estão invertidos: 5 para interpor e 8 para arrazoar."],
# 67 processo penal — prazo do inquérito com réu preso (A)
["Certa. Art. 10 do CPP: preso, o inquérito termina em 10 dias contados da execução da prisão; solto, em 30.",
 "Trinta dias é para o investigado solto.",
 "Quinze mais quinze é a regra do inquérito da Justiça Federal com preso (Lei 5.010/66), não a regra geral do CPP.",
 "Noventa dias é prazo da Lei de Drogas para investigado solto, não a regra geral."],
# 68 previdenciário — classes de dependentes (D)
["A mãe só entra se não houver dependente da primeira classe.",
 "A dependência do cônjuge é presumida (art. 16, §4º). Quem precisa comprovar é a mãe.",
 "Não há rateio entre classes diferentes. A primeira exclui a segunda (art. 16, §1º).",
 "Certa. Esposa é da primeira classe, com dependência presumida. A mãe é da segunda e fica excluída (art. 16, §1º, da Lei 8.213/91)."],
# 69 previdenciário — carência do salário-maternidade (C)
["Dez contribuições é a carência da contribuinte individual, da especial e da facultativa (art. 25, III), não da empregada.",
 "Empregada, avulsa e doméstica também recebem salário-maternidade.",
 "Certa. Art. 26, VI, da Lei 8.213/91: o salário-maternidade da empregada independe de carência.",
 "Doze contribuições é a carência do auxílio por incapacidade, não do salário-maternidade."],
# 70 trabalho — estabilidade da gestante (B)
["A estabilidade vai até cinco meses após o parto, não 120 dias. Os 120 dias são da licença-maternidade.",
 "Certa. Art. 10, II, b, do ADCT, com a Súmula 244, I, do TST e o Tema 497 do STF: basta a gravidez existir na dispensa, mesmo que o empregador não saiba.",
 "A comunicação ao empregador não é requisito.",
 "Exame entregue também não é requisito. O que importa é a gravidez na data da dispensa."],
# 71 trabalho — fracionamento das férias (A)
["Certa. Art. 134, §1º, da CLT: com concordância do empregado, até três períodos, um com pelo menos 14 dias corridos e os outros com pelo menos 5 cada.",
 "O limite é de três períodos, não quatro.",
 "Dois períodos com mínimo de 10 dias era a regra antes da reforma.",
 "Não há obrigação de três períodos iguais: são até três, com os mínimos de 14 e de 5 dias."],
# 72 trabalho — horas in itinere (D)
["A existência de transporte público deixou de importar depois da reforma.",
 "Hora in itinere foi extinta pela Lei 13.467/2017.",
 "Não sendo computado na jornada, esse tempo não gera hora extra.",
 "Certa. Art. 58, §2º, da CLT: o deslocamento até o posto de trabalho, mesmo em condução do empregador, não conta na jornada."],
# 73 trabalho — intervalo intrajornada (C)
["Depois da reforma, paga-se só o período suprimido, e a natureza é indenizatória, não salarial.",
 "Para jornada acima de 6 horas, o mínimo é de uma hora (art. 71, caput).",
 "Certa. Art. 71, §4º: paga-se só o tempo suprimido (30 minutos), com 50%, como indenização.",
 "Não existe pagamento em dobro do intervalo."],
# 74 trabalho — extinção por acordo (B)
["Por acordo, ela movimenta até 80% do FGTS. Aviso e multa vêm pela metade.",
 "Certa. Art. 484-A: aviso indenizado e multa do FGTS pela metade, demais verbas inteiras, saque de até 80% do FGTS e sem seguro-desemprego.",
 "Há verbas rescisórias, umas pela metade e outras inteiras.",
 "Não é dispensa sem justa causa: não há seguro-desemprego e parte das verbas cai pela metade."],
# 75 processo do trabalho — rito sumaríssimo (A)
["Certa. Art. 852-A da CLT: até 40 salários mínimos segue o sumaríssimo, salvo quando a Administração direta, autárquica ou fundacional é parte. Empresa privada não entra na exceção.",
 "O rito sumário (de alçada) é para causas de até 2 salários mínimos (Lei 5.584/70).",
 "O ordinário é para causas acima de 40 salários mínimos ou com a Administração Pública.",
 "Não há rito especial por ser empresa privada."],
# 76 processo do trabalho — recurso contra sentença (D)
["Recurso de revista é contra acórdão de TRT, para o TST (art. 896).",
 "Agravo de petição é na execução (art. 897, a).",
 "Apelação não existe no processo do trabalho.",
 "Certa. Art. 895, I, da CLT: contra decisão definitiva ou terminativa da Vara cabe recurso ordinário, em 8 dias."],
# 77 processo do trabalho — prescrição (C)
["A prescrição quinquenal limita o período cobrável aos cinco anos anteriores ao ajuizamento.",
 "O prazo após a extinção é de dois anos, não um.",
 "Certa. Ela ajuizou dentro de dois anos da dispensa e cobra os cinco anos anteriores ao ajuizamento (art. 7º, XXIX, da CF; Súmula 308, I, do TST).",
 "Não são só dois anos: os dois anos são o prazo para ajuizar, e o alcance é de cinco."],
# 78 processo do trabalho — preposto ausente (B)
["Arquivamento é quando falta o reclamante.",
 "Certa. Art. 844, §5º, da CLT: ausente o reclamado, mas presente o advogado, a contestação e os documentos são aceitos.",
 "A reforma afastou justamente essa revelia total quando o advogado comparece com a defesa.",
 "Não há adiamento automático previsto."],
# 79 processo do trabalho — honorários de sucumbência (A)
["Certa. Art. 791-A da CLT: de 5% a 15% sobre a liquidação, o proveito econômico ou, se não der para medir, o valor atualizado da causa.",
 "A faixa da CLT é de 5% a 15%.",
 "De 10% a 20% é a faixa do CPC (art. 85, §2º), não a da CLT.",
 "Há honorários de sucumbência na Justiça do Trabalho desde a reforma de 2017."],
]
