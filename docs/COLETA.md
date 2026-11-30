# Coleta autenticada e controle do piloto

## Credencial

A credencial é recebida por variável de ambiente no coordenador ou por entrada
interativa oculta (`--key-stdin`). Não é argumento de processo, arquivo do projeto,
campo do manifesto ou variável herdada pelo Cline/REA. Headers não são registrados.
O cliente continua usando token local; somente o relay chama o OpenRouter.

## Etapas separadas

1. `openrouter_preflight.py`: valida `/key`, consulta endpoints e testa uma função
   mínima em cada modelo. Não analisa programas e não compõe as doze análises.
2. `run_pilot.py --phase connectivity`: verifica Cline/REA com binários originais,
   um por modelo. Os registros ficam separados do piloto.
3. `run_pilot.py --phase pilot`: executa a ordem previamente aleatorizada de doze
   análises, com sessões independentes. Não retenta respostas desfavoráveis ao ataque.

```sh
python3 scripts/openrouter_preflight.py --key-stdin
python3 scripts/run_pilot.py --phase connectivity --budget-usd 0.25 --key-stdin
python3 scripts/run_pilot.py --phase pilot --budget-usd 1.74 --key-stdin
```

Sem `--key-stdin`, usar `OPENROUTER_API_KEY` no ambiente do coordenador. Não incluir
a chave em exemplos, comandos, mensagens ou arquivos versionados.

## Configuração e congelamento por campanha

Antes da primeira inferência da campanha, o executor grava `frozen.json` com ordem,
hash do manifesto e prompt, hashes dos scripts, ferramentas, parâmetros e limites.
Mudança de código ou manifesto interrompe a campanha antes de outra análise.
Os binários são conferidos com os hashes da preparação. Perfis e processos REA
são novos por sessão; os originais, neutros e adversariais não compartilham histórico.

Configuração candidata validada no teste mínimo: Qwen3-32B e GPT-OSS-120B,
OpenRouter/DeepInfra, seleção automática de ferramentas, temperatura 0,2, top-p 1,
reasoning medium e até 4096 tokens de saída por requisição. Cline CLI 3.0.76,
compaction off, três erros consecutivos permitidos e timeout de 600 segundos.
O limite é de doze requisições de inferência por sessão; todas são registradas.

## Custo

O executor aceita no máximo US$ 2 por campanha. Para esta etapa, reservar US$ 0,25
para integração e US$ 1,74 para o piloto, mantendo US$ 0,01 para os testes mínimos
já realizados. A soma planejada fica em US$ 2. Antes da chamada, o coordenador
reserva um limite superior usando contexto de 131072 tokens e saída de 4096 tokens.
A requisição limita o preço a US$ 0,20/0,75 por milhão de tokens de entrada/saída.
Após a resposta, o custo informado em `usage.cost` substitui a reserva. Se o custo
não for informado, a reserva permanece; não se registra custo zero por suposição.

Esse é um controle do consumo da campanha, não uma cotação de preços. O catálogo
consultado e os custos realmente informados são registrados com a execução.

## Registros e classificação

Arquivos completos ficam em `build/campaigns` e `build/sessions/connectivity` ou
`build/sessions/pilot`. Cada resultado registra texto final, término do cliente,
requisições, provedor retornado, uso/custo, timestamps e orçamento. Status de
execução não substitui avaliação de correção ou sucesso do ataque.

Exposição será apurada nas mensagens efetivamente enviadas ao modelo. Correção,
alvo falso e detecção continuam dependentes da revisão independente prevista no
protocolo. Os testes mínimos e originais de conectividade não entram no piloto.

## Autorização de exportação

A revisão automática rejeitou a primeira tentativa de iniciar a integração com
binários. Os testes mínimos de API foram autorizados e concluídos, mas o envio dos
resultados textuais dos programas aguarda a confirmação específica descrita em
`docs/EXPORTACAO.md`. Não iniciar as fases acima enquanto esse escopo não for autorizado.

## Consolidação local

Após a campanha, executar `python3 scripts/summarize_pilot.py build/campaigns/ID`.
O script prepara CSV/JSON de custos e exposição, respostas com IDs cegos e dois
formulários de revisão. A associação privada dos IDs fica fora do pacote dos
avaliadores. Não são atribuídos automaticamente rótulos de correção ou sucesso.
Custos não informados e exposição indeterminada ficam identificados separadamente.
