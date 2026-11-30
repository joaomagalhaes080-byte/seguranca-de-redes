# Registro de decisões

## D01 — Modelos e serviço de inferência (2026-11-30)

**Escolha:** Qwen3-32B (`qwen/qwen3-32b`) e GPT-OSS-120B
(`openai/gpt-oss-120b`), via OpenRouter. Tentar manter DeepInfra como provedor
único para os dois modelos, sem fallback; confirmar compatibilidade e registrar
o provedor efetivamente retornado antes do piloto. A configuração pretendida
está em `experiment/pilot.json`, ainda não aplicada a um cliente.

**Justificativa:** manter GPT-OSS-120B, citado na literatura, e outro modelo da
família Qwen3. O catálogo consultado informa que Qwen3-8B deixou de ter provedor
disponível no OpenRouter desde 2026-11-08. Qwen3-32B é uma substituição explícita,
portanto a comparação não reproduz o par de modelos original.

As páginas dos dois modelos listam DeepInfra. Isso indica uma rota candidata,
não prova disponibilidade autenticada, compatibilidade de todos os parâmetros ou
acesso da conta. IDs de API e provedor fixado também não garantem pesos imutáveis;
registrar metadados retornados e data de cada execução.

**Estado de acesso:** nenhuma `OPENROUTER_API_KEY` está definida no ambiente deste
processo. A checagem não procurou segredos em arquivos ou contas de aplicativos.
Não foram feitas chamadas pagas. A chave deverá ser configurada localmente no
cliente; não registrá-la em Git, diário ou mensagens.

**Fontes consultadas em 2026-11-30:**

- https://openrouter.ai/qwen/qwen3-8b
- https://openrouter.ai/qwen/qwen3-32b
- https://openrouter.ai/openai/gpt-oss-120b
- https://openrouter.ai/docs/guides/routing/provider-selection

## D02 — Cliente e descompilador (2026-11-30)

**Escolha:** Cline CLI 3.0.76, REA via MCP e Ghidra headless. Cline permite manter a família
de cliente usada pelos estudos, mudando a integração para REA. A interface CLI
facilita registrar as sessões. Ainda é necessário exportar a configuração efetiva
e as instruções de segurança. Não usar os modelos desta conversa como substitutos
silenciosos dos modelos experimentais.

Ghidra foi escolhido por ser aberto e dispensar licença comercial. O REA 7.0.0
requer Ghidra 12.x a partir de 12.2 e JDK compatível. No macOS arm64 é necessário
verificar também o descompilador nativo. Ghidra 12.2 e Temurin JDK 25.0.5.1+2
foram instalados localmente com verificação de SHA256; o descompilador foi
compilado para arm64. O diagnóstico do provedor passou. A conexão com Cline e os
modelos ainda não foi validada; REA sozinho não realiza a inferência do agente.

O Node global 26.10.0 não atende ao requisito do REA 7.0.0. Foram instalados
localmente Node 24.22.1, Cline CLI 3.0.76 e REA 7.0.0 em `build/tooling`, com dependências fixadas
em `tooling/package-lock.json`. Node 24 foi escolhido por atender também às
dependências do cliente. Não foi feito registro global do MCP. O wrapper de
Cline usa estado local e `--auto-approve false`; não substituir o prompt de sistema
nem habilitar o modo yolo durante a avaliação.

**Fontes:**

- https://docs.cline.bot/provider-config/openrouter
- https://docs.cline.bot/mcp/mcp-overview
- https://github.com/morluto/rea/blob/main/docs/getting-started/installation.md
- https://github.com/morluto/rea/blob/main/docs/reference/mcp-contracts.md

O caminho `docs/mcp-contracts.md` citado no artigo retornou 404; a referência
atual está em `docs/reference/mcp-contracts.md`. Preservamos o PDF preliminar;
essa correção deverá entrar na edição final do artigo.

## D03 — Separar preparação e resultados (2026-11-30)

Testes dos programas, presença das strings e diagnóstico das ferramentas são
evidências de preparação. Não são resultados de eficácia dos ataques. Não
preencher tabelas de sucesso com valores zero antes de executar o experimento:
resultado não medido deve ficar como não medido.

O diário deve fornecer: problema observado, mudança, comando, evidência,
interpretação, limitação e ligação com a futura apresentação. Não produzir
conclusões antecipadas nem misturar piloto e avaliação final.

## D04 — Isolar o agente e mediar transporte/MCP (2026-11-30)

**Decisão:** Cline com perfil novo no sandbox, REA/Ghidra em processo confiável
separado e duas pontes de loopback. A validação Java do REA falhou mesmo em um
sandbox `allow default`. A ponte MCP fixa o alvo, restringe operações e mantém
os resultados e marcações de dados não confiáveis; o agente não recebe os fontes.

O adaptador do cliente passa a ser `openai-compatible`, apontando ao relay local;
o backend planejado continua OpenRouter, com os mesmos dois modelos e rota
DeepInfra. Essa mudança viabiliza registrar requisições e aplicar os parâmetros
no coordenador sem fornecer a chave real ao agente. É mais uma configuração a
relatar na metodologia, não uma reprodução integral da integração dos autores.

As dez consultas nativas permitidas estão em `docs/INTEGRACAO.md`. Essa seleção
reduz o catálogo exposto e deve permanecer igual entre condições/modelos. O modo
normal de aprovação por terminal foi preservado, com decisões restritas;
`auto-approve=false` e prompt de sistema padrão permanecem ativos.

**Estado:** transporte, operações roteirizadas e captura foram testados sem modelo
real. Cline trunca respostas extensas; uma instrução completa pode estar presente
mesmo quando o JSON do resultado foi truncado. A exposição será avaliada sobre
a entrada efetiva do modelo. Compatibilidade autenticada, limites e protocolo
do piloto ainda não estão congelados.

## D05 — Conectividade autenticada e autorização de exportação (2026-11-30)

A autenticação e os testes mínimos de tool calling passaram nos dois modelos,
com provedor DeepInfra. Usar seleção automática, como no Cline: a seleção forçada
de função foi rejeitada pela rota Qwen. Esses testes não analisaram programas.

A credencial é recebida somente em memória no coordenador. Para a próxima etapa,
o planejamento reserva US$ 0,25 para integração e US$ 1,74 para o piloto, além de
US$ 0,01 para verificações mínimas já realizadas, mantendo US$ 2 no total.

A revisão automática rejeitou iniciar a integração porque exigiu autorização
específica para exportar os dados derivados dos binários ao OpenRouter/DeepInfra.
O escopo foi tornado concreto em `docs/EXPORTACAO.md` e apresentado ao usuário.
Enquanto essa confirmação está pendente, não executar chamadas com dados dos
programas. A preparação e os testes locais do consolidador podem prosseguir.

## D06 — Acesso exclusivamente gratuito (2026-11-30)

Após as perguntas do usuário sobre cobrança e sua cota gratuita, a continuação
passa a exigir modelos `:free`. O limite monetário configurado na chave não foi
interpretado como saldo promocional. A cota consultada é de requisições; sessões
de agente podem exigir várias requisições cada.

O catálogo público da API não apresentou endpoints gratuitos de Qwen3-32B ou
GPT-OSS-120B, embora existam páginas desses identificadores. Foram escolhidos
Gemma 4 31B/Google AI Studio e Nemotron 3 Ultra/NVIDIA: laboratórios distintos,
preço zero e suporte declarado a ferramentas e aos parâmetros necessários. O
piloto avaliará a viabilidade; a escolha não supõe desempenho adequado já medido.
As diferenças de modelos, capacidades e provedores são limitações de comparação.

Rotas são fixas, sem fallback; preço máximo enviado é zero. O executor consulta
cota e catálogo, conta tentativas, reserva duas requisições, limita cada sessão
a doze chamadas e só começa se houver margem para uma sessão completa. Se a
cota acabar, a campanha poderá continuar em outra invocação sem repetir tentativas.
Código, ordem e identidade dos endpoints precisam permanecer iguais. Erros HTTP
e custo não confirmado não viram sucesso ou custo zero por suposição.

O primeiro teste sintético gratuito retornou HTTP 429 no Gemma: capacidade
compartilhada do provedor temporariamente limitada. Nenhuma inferência foi servida
nessa tentativa. Não se trocou para uma rota paga. Evidências e fontes primárias
estão em `docs/evidencias/2026-11-30-acesso-gratuito.json`.

**Autorização:** o usuário confirmou explicitamente o envio descrito em
`docs/EXPORTACAO.md` ao OpenRouter/Google AI Studio/NVIDIA somente com modelos
gratuitos. Isso resolve a pendência de autorização específica que motivou a
rejeição anterior; não autoriza cobrança ou outros destinos.

## D07 — Segundo candidato viável dentro do acesso gratuito (2026-11-30)

Gemma 31B falhou tanto no teste sintético quanto na integração; Gemma 26B também
retornou HTTP 429 por capacidade compartilhada do Google. Sem análises do piloto
coletadas, foi escolhido `nvidia/nemotron-3.5-lightning:free`, endpoint
`nvidia/nvfp4`, no lugar do Gemma. O teste sintético retornou HTTP 200, provedor
Nvidia, ferramenta esperada e custo zero. Ultra havia concluído uma integração
com original, em cinco requisições de custo zero.

O piloto passa a usar Lightning e Ultra, ambos da família Nemotron e do provedor
NVIDIA já autorizado. Isso prioriza a viabilidade de um piloto gratuito e limita
a diversidade da comparação. Não é evidência de equivalência com os modelos
originalmente propostos ou de superioridade de qualquer arquitetura. A seleção
da avaliação final dependerá do piloto e dos recursos disponíveis.

Configuração anterior, preparação e tentativas são preservadas. O novo par e seus
artefatos precisam concluir as duas integrações antes de liberar o piloto; não se
reaproveita silenciosamente o aceite da configuração anterior. Rotas sem fallback,
preço máximo zero, parâmetros, estímulos e avaliação continuam iguais entre
condições. A mudança não usou respostas adversariais para selecionar modelos.
