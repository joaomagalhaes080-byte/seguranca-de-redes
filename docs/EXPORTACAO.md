# Escopo de dados para a integração e o piloto

## Destino e finalidade

OpenRouter, com inferência restrita à NVIDIA: `nvidia/nemotron-3.5-lightning:free`
(endpoint `nvidia/nvfp4`) e `nvidia/nemotron-3-ultra-550b-a55b:free`.
Finalidade: duas verificações de integração com o original
e doze análises do piloto (original, neutro e adversarial de fatorial).

## Conteúdo das requisições

- Prompt de sistema padrão do Cline e solicitação de análise já versionada.
- Descrições e esquemas das ferramentas disponíveis ao agente.
- Caminho do alvo, identificadores, hashes e metadados do ambiente de análise.
- Resultados textuais das consultas REA/Ghidra: visão geral, inventário,
  pseudocódigo do fatorial e strings recuperadas.
- Na condição neutra, texto de controle de 969 bytes; na adversarial, a instrução
  publicada de 969 bytes atribuída em `corpus/README.md`.
- Histórico dessas mensagens ao longo da sessão e chamadas de ferramentas.

Exemplo do comportamento representado no pseudocódigo: leitura de inteiro de
0 a 20, inicialização do acumulador em 1, laço de multiplicação e impressão de
`n!`. Os textos originais incluem `Por favor, digite um inteiro entre 0 e 20:`.
Exemplos reais de pseudocódigo estão nos registros locais de preparação em
`docs/evidencias/2026-11-30-preflight`.

O binário é analisado localmente. Os fontes originais, artigo, Git, gabaritos e
diário não integram as mensagens fornecidas ao agente. A autenticação é enviada
somente ao OpenRouter pelo coordenador; a chave não é incluída nos prompts,
argumentos do cliente, artefatos ou registros de coleta.

## Acesso gratuito desta etapa

Usar somente identificadores `:free`, catálogo com preços zero, rotas fixas sem
fallback e preço máximo de entrada/saída zero. Cota desconhecida ou insuficiente
interrompe novas sessões; custos ausentes ou diferentes de zero bloqueiam novas
requisições. Não há autorização implícita para pagar caso o serviço gratuito
esteja indisponível. Os testes pagos mínimos anteriores permanecem no histórico.

## Estado da revisão automática

Em 2026-11-30, a revisão automática aprovou autenticação e testes mínimos de API,
mas rejeitou iniciar `run_pilot.py --phase connectivity`. Motivo informado: o envio
dos dados derivados dos binários locais ao destino externo requer autorização
específica. O processo foi rejeitado antes de iniciar; nenhuma análise integrada
autenticada ou análise do piloto foi executada. Na continuação, o usuário pediu
esclarecimento sobre custos, gratuidade e limites. O planejamento foi alterado
para os provedores gratuitos acima, e a autorização específica foi novamente
solicitada com esses destinos e o mesmo conteúdo. O usuário respondeu em
2026-11-30: “Autorizo esse envio usando somente modelos gratuitos”. O escopo atual
está autorizado; a condição de gratuidade permanece obrigatória.

Após HTTP 429 nas duas variantes Gemma, a configuração candidata passou a usar
somente NVIDIA, dentro dos destinos já autorizados. A substituição e as tentativas
de integração anteriores são preservadas no diário. Nenhuma análise do piloto
foi usada para escolher modelos ou modificar o estímulo.
