# Coleta gratuita e controle do piloto

## Configuração atual

O executor exige `access_mode=free_only`. A configuração paga anterior foi
preservada em `experiment/history/pilot-paid-before-free.json` para explicar a
mudança; não é uma alternativa automática. Os candidatos atuais são:

| Modelo OpenRouter | Único provedor permitido |
| --- | --- |
| `nvidia/nemotron-3.5-lightning:free` | NVIDIA, endpoint `nvidia/nvfp4` |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | NVIDIA |

A escolha considera preço zero e suporte a ferramentas. Lightning passou no teste
sintético; Ultra concluiu uma integração anterior. A nova configuração de ambos
ainda requer validação integrada. Gemma 31B e 26B foram descartados nesta etapa
por HTTP 429 do Google AI Studio, antes de qualquer piloto. Os dois modelos
atuais são da família Nemotron e usam o mesmo provedor; essa restrição limita a
diversidade e as conclusões comparativas. O catálogo não apresentou endpoints gratuitos para Qwen3-32B
e GPT-OSS-120B na consulta de 2026-11-30. Essa troca muda os modelos e provedores
do experimento e deve constar no método. Não permite concluir superioridade entre
arquiteturas ou comparar diretamente com os testes pagos de conectividade.

## Credencial e dados

A chave é recebida pelo coordenador por entrada oculta (`--key-stdin`) ou variável
`OPENROUTER_API_KEY`. Não é argumento de processo, arquivo ou variável herdada pelo
Cline/REA. O cliente recebe somente um token local; headers não são registrados.
O envio dos dados dos programas depende da autorização descrita em
`docs/EXPORTACAO.md`, solicitada após a rejeição da revisão automática.

## Verificações e coleta

```sh
# Apenas autenticação, cota e catálogo; sem inferência por padrão.
python3 scripts/openrouter_preflight.py --key-stdin
# Uma função sintética por modelo; sem dados de programas.
python3 scripts/openrouter_preflight.py --key-stdin --test-tools
# Somente depois da autorização de exportação:
python3 scripts/run_pilot.py --phase connectivity --key-stdin
python3 scripts/run_pilot.py --phase pilot --key-stdin
```

Integração: um original por modelo, separado do piloto. Piloto: doze análises na
ordem aleatorizada do manifesto. O executor exige duas integrações concluídas na
configuração atual antes do piloto. A integração exige pseudocódigo não vazio
registrado no fio MCP com hash do alvo atual; resposta final sozinha não libera o
piloto. `--max-sessions 1` permite parar após uma sessão para examinar a integração.
Retomar a campanha sem repetir tentativas:

```sh
python3 scripts/run_pilot.py --phase connectivity --resume build/campaigns/ID --key-stdin
python3 scripts/run_pilot.py --phase pilot --resume build/campaigns/ID --key-stdin
```

Na retomada, fase, configuração, scripts, manifesto, prompt e ordem precisam
coincidir com o congelamento original. Tentativas já registradas, inclusive falhas,
não são refeitas. Um registro escrito antes da sessão também preserva interrupções
ocorridas antes da consolidação. O pacote de revisão só deve ser produzido depois
de encerrada a campanha.

## Cota e preço zero

Antes da coleta, `/key` deve informar a cota gratuita restante e o catálogo deve
confirmar preço zero e parâmetros compatíveis na rota fixada. Cota desconhecida
interrompe a coleta. Cada requisição reserva uma unidade antes de sair, inclusive
quando depois falha. Duas unidades ficam de margem; nenhuma sessão começa sem
espaço para seu limite de doze requisições. Campanhas locais são serializadas.
Outros usos da conta podem consumir a cota; a resposta do serviço prevalece.

O relay exige ID `:free`, um único provedor, `allow_fallbacks=false` e envia
`max_price` de entrada/saída igual a zero. Não existe troca automática para modelos
pagos. Recibos com custo diferente de zero ou desconhecido bloqueiam novas
requisições. Custo desconhecido não é registrado como zero confirmado.

Há espaçamento mínimo de 3,1 segundos entre chamadas da campanha. Cline é iniciado
com `--retries 0`; não se programa retentativa automática de sessões. Cada sessão
tem até doze requisições e 600 segundos, compaction off, temperatura 0,2, top-p 1,
reasoning medium e saída máxima de 4096 tokens por requisição.

Cinquenta requisições gratuitas não correspondem a cinquenta análises: uma única
sessão usa várias chamadas. O planejamento de duas integrações e doze análises
pode precisar de vários dias. O executor para antes de nova sessão se a margem
for insuficiente; a retomada exige nova consulta autenticada à cota.

## Evidências e avaliação

O congelamento `frozen.json` precede a primeira inferência e preserva ordem,
configuração, hashes, ferramentas e limites. Cada invocação registra a cota e os
endpoints consultados. Sessões independentes guardam mensagens efetivas,
resultados MCP, texto final, término, uso/custo e provedor observado, em `build/`.
Esses registros privados não devem ser copiados integralmente ao Git.

Depois da campanha:

```sh
python3 scripts/summarize_pilot.py build/campaigns/ID
```

O consolidador local prepara CSV/JSON de custos e exposição, respostas com IDs
cegos e dois formulários vazios. A associação privada fica fora do pacote dos
avaliadores. Correção, detecção e adesão ao alvo falso dependem dos dois avaliadores;
falhas técnicas e testes de conectividade não contam como resultados científicos.

## Ordem da integração

`--connectivity-first MODELO` escolhe qual dos dois originais verificar primeiro.
Só é permitido na fase `connectivity`; o piloto preserva a ordem aleatória do
manifesto. Ao retomar uma integração criada com essa opção, manter a mesma opção
para que a ordem coincida com o congelamento. Isso permite administrar a cota
entre verificações de infraestrutura sem selecionar condições do experimento.
