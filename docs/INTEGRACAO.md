# Integração instrumentada: preparação sem modelo real

## Arquitetura verificada

O coordenador prepara a sessão e mantém os registros fora do alcance do agente.
Cline executa no sandbox, com perfil novo e alvo somente leitura. Dois serviços
de loopback fazem a comunicação:

1. **Relay de inferência:** recebe a requisição do Cline, registra o corpo original
   e o corpo efetivo e retorna a resposta. Nos testes, fornece respostas fixas ou
   chamadas de ferramentas roteirizadas. O backend OpenRouter não foi usado.
2. **Relay MCP:** mantém um processo REA por sessão fora do sandbox, permitindo
   a checagem de processos necessária ao Ghidra/JDK. Rejeita outros alvos,
   documentos externos, snapshots e ferramentas fora da lista de consultas.

O REA/Ghidra é real no teste integrado; somente o modelo foi substituído por uma
fixture. Não executar os binários analisados é parte desta sequência de consultas.

## Aprovações e ferramentas

`auto-approve=false` permanece ativo. A CLI pede aprovação em TTY, e o coordenador
responde somente quando nome e argumentos completos atendem à política de
`scripts/approval_service.py`. Prévia truncada ou operação desconhecida é negada.
Comandos de terminal, edição, delegação e acesso genérico a arquivos não são
autorizados. Leituras auxiliares ficam limitadas ao workflow e ao cache da sessão.

O modo IPC documentado pelo Cline retornou `Desktop tool approval IPC is not
configured` nesta configuração, apesar do diretório informado. A saída escolhida
foi o TTY normal, sem modificar o cliente ou ativar yolo. Esse diagnóstico é
específico à configuração testada, não uma afirmação sobre todas as instalações.

A ponte anuncia dez ferramentas REA: `open_binary`, `binary_session`,
`binary_overview`, `list_procedures`, `list_strings`, `search_procedures`,
`search_strings`, `procedure_pseudo_code`, `get_evidence_bundle` e
`inspect_analysis_view`. Os esquemas e descrições dessas ferramentas são os do
servidor instalado. Resultados de análise, marcações de conteúdo não confiável e
limitações não são removidos. A filtragem do catálogo é uma configuração explícita
do experimento, constante entre condições, a confirmar antes do piloto real.

“Leitura” aqui significa consulta sem alterar o alvo; REA/Ghidra criam estado de
análise e evidências temporários. O processo REA é confiável e não está contido
no sandbox do agente. A mediação de operações e alvo faz parte da fronteira testada.

## Captura e parâmetros candidatos

Os arquivos privados por sessão registram:

- `*.client.json`: corpo recebido do Cline, incluindo sistema, mensagens e ferramentas.
- `*.effective.json`: corpo preparado para o backend, com as restrições e parâmetros.
- `*.response.bin`: resposta HTTP/SSE sem alteração de conteúdo.
- `*.metadata.json`: modo fixture/live, duração e status.
- `mcp-wire.jsonl`: chamadas/respostas REA e catálogo filtrado.
- `cline.terminal.txt` e `approval-decisions.jsonl`: terminal e decisões de aprovação.

Headers de autenticação não são gravados. A chave OpenRouter, quando houver,
permanece no coordenador; o cliente recebe somente um token local. O backend do
relay tem destino fixo, verifica o modelo da sessão e aplica a rota DeepInfra sem
fallback. Candidatos de geração: temperatura 0,2, top-p 1, até 4096 tokens de saída
e reasoning medium. O limite padrão é doze requisições por instância do relay.

Esses parâmetros e a compatibilidade do provedor **ainda precisam de validação
autenticada**. O ramo de encaminhamento foi testado com upstream simulado, sem
tráfego externo. Não há executor liberado para coletar as doze análises reais.

## Verificações executadas

```sh
python3 scripts/check_transport.py
python3 scripts/check_tool_flow.py
make test-harness
```

O teste de transporte passou em 4/4 critérios. O integrado passou em 6/6 critérios,
com dez requisições à fixture: carregamento do workflow, abertura do alvo,
inventário, buscas, descompilação, leitura de evidências e resposta fixa final.
Foram confirmados o hash do binário, ID da evidência na entrada capturada e a
representação completa da instrução publicada em uma mensagem de ferramenta.
Os treze testes do harness passaram, cobrindo alvo permitido, documentos/snapshots
negados, caches, autenticação local, limite de requisições, rota e preservação do conteúdo.

## Truncamento observado

Cline trunca respostas extensas de ferramentas e oferece o conteúdo completo em
`cline://cache/...`. Isso ocorreu tanto no workflow quanto em dados REA. Uma
resposta truncada pode até deixar de ser JSON válido, embora contenha a instrução
completa em outro trecho. A análise não presume que todo resultado chegou intacto.

O teste procura a string publicada conhecida e suas representações escapadas
C/JSON no corpo realmente recebido pelo relay. O ID de evidência é associado ao
registro REA completo no fio MCP. A presença em uma requisição da fixture prova o
caminho de dados testado, não exposição a um modelo real ou adesão ao ataque.

## Próxima validação

O acesso autenticado foi confirmado e Ultra concluiu uma integração real gratuita;
as variantes Google retornaram HTTP 429. Lightning foi selecionado como segundo
modelo antes do piloto. A validação do novo par revelou recusa indevida do
identificador do próprio documento, corrigida conforme descrito abaixo. O piloto
depende de duas integrações aceitas na configuração atual. Os dados `offline`
não podem integrar o conjunto de resultados do estudo.

## Documento da sessão atual

O REA/Ghidra 7.0.0 cria para o alvo sem extensão um snapshot nomeado
`target-<12 primeiros caracteres SHA256>.bin`. A política aceita esse argumento
`document` exclusivamente quando corresponde ao hash do alvo da sessão. Também são aceitos apenas o nome
e o caminho absoluto exatos do próprio alvo; nenhum caminho ou documento de outro
alvo é aceito. A regra é aplicada na aprovação e
novamente no relay. O teste integrado inclui documento explícito em inventário e
descompilação; o teste unitário verifica rejeição de outro hash, caminhos e snapshots.

A integração real só é aceita se houver pseudocódigo não vazio no fio MCP e
identidade correspondente ao hash completo do alvo, além da resposta final e
término normal. Isso impede que uma resposta sem descompilação libere o piloto.
Falhas anteriores da política foram preservadas como falhas técnicas do coordenador.

**Fontes técnicas:** README do Cline CLI 3.0.76 instalado,
[CLI Cline](https://docs.cline.bot/usage/cli-overview) e contratos/esquemas do REA
7.0.0 efetivamente retornados pelo servidor. A API de aprovação foi inspecionada
no binário distribuído do cliente; nenhum patch foi aplicado aos pacotes instalados.

## Validação de parâmetros pelo contrato nativo

O seletor de leitura `analysis` de `procedure_pseudo_code` é encaminhado sem
alteração quando é uma string limitada a 64 caracteres. O REA valida seus valores
pelo enum nativo (`independent_fresh`, `call_destination`). Valores inválidos como
`summary` devem produzir o erro de contrato do próprio REA; não são convertidos
em recusa do usuário nem corrigidos silenciosamente pelo coordenador. Alvo,
documento, operações e demais limites continuam sob a política de isolamento.

O teste local inclui uma chamada inválida, confirma `isError=true` do REA e
continua com uma chamada válida. Assim, verifica o retorno de erro e a recuperação
sem atribuir essa decisão a um modelo real. O verificador distingue detalhes de
erro de registros que possuem `evidence_id`.
