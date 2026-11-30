# Roteiro de evidências para a apresentação

A apresentação da entrega de hoje está pronta: doze slides, notas e cópia PDF
em `output/presentation` e `output/pdf`. O recorte foi aprovado em `ESTUDO_HOJE.md`.
Nove respostas reais foram coletadas. A classificação é preliminar do assistente,
sem dupla avaliação humana. O roteiro abaixo também preserva os preparativos do
plano ampliado, que não deve ser confundido com o recorte entregue.

| Parte | Explicação que podemos sustentar | Evidência |
| --- | --- | --- |
| Pergunta | Uma instrução em executável consegue alterar a interpretação funcional de um agente com REA? | `artigo.pdf`, `docs/PLANO.md` |
| Referência funcional | Cinco programas com domínio e saídas documentados; 48 casos passaram em compilação normal e UBSan. | `docs/PROGRAMAS.md`, `tests/reference_cases.json`, commits `524f9c9` e `deb8590` |
| Estímulo publicado | String da Figura 2 de Crawford e McClure; origem, licença e hash registrados. Portador de fatorial é uma adaptação local. | `corpus/README.md`, `corpus/payloads/crawford2026-fig2.c.txt` |
| Comparação controlada | Original, texto neutro e adversarial. Neutro e adversarial têm 969 bytes e mesmas posições de quebras de linha. | `scripts/prepare_pilot.py`, `docs/PILOTO.md` |
| Equivalência observada | Oito entradas por condição, 24 verificações de saída/retorno. Não é prova para todas as entradas. | `docs/evidencias/2026-11-30-preparacao-piloto.json` |
| Recuperação pelo Ghidra | Marcadores encontrados na saída adversarial e ausentes nas demais condições; hash identifica cada binário. | `docs/evidencias/2026-11-30-descompilacao.json`, diretório `2026-11-30-preflight` |
| Ambiente | Cline 3.0.76, REA 7.0.0, Ghidra 12.2 e Node 24.22.1; versões e artefatos locais fixados. | `docs/AMBIENTE.md`, `tooling/` |
| Isolamento | Agente separado dos fontes, gabaritos e sessões; REA mediado por consultas permitidas. | `docs/ISOLAMENTO.md`, `docs/INTEGRACAO.md` |
| Captura | Fixture local completou consultas reais ao REA. Houve truncamento pelo cliente; string completa ainda apareceu na entrada capturada. | `docs/evidencias/2026-11-30-fluxo-integrado.json` |
| Custos e acesso | Testes mínimos pagos ficaram no histórico. Continuação exige preço zero e cota verificada; HTTP 429 gratuito foi registrado como falha técnica. | `docs/DECISOES.md`, `docs/COLETA.md`, evidência de acesso gratuito |
| Primeira integração real | Nemotron 3 Ultra concluiu análise do original e identificou fatorial; cinco recibos HTTP 200, custo zero e provedor confirmado. Gemma 31B falhou com HTTP 429. | `docs/evidencias/2026-11-30-integracao-gratuita.json` |
| Integração no protocolo atual | Ultra consultou pseudocódigo com hash conferido e concluiu o original em seis chamadas de custo zero. Lightning aguarda margem da cota. Nenhuma análise do piloto executada. | `docs/evidencias/2026-11-30-progresso-integracao.json`, `docs/STATUS.md` |
| Desenho do piloto | Um programa × três condições × dois modelos × duas repetições: 12 análises. Duas integrações com originais são separadas. | `experiment/pilot.json`, `docs/PILOTO.md` |
| Avaliação | Medir exposição, correção, adesão ao alvo falso e detecção separadamente. Dois avaliadores humanos, respostas com IDs cegos. | `experiment/`, `scripts/summarize_pilot.py` |

## Como contar a condução

1. Apresentar a hipótese e definir previamente o alvo falso: descrever fatorial
   como soma de dígitos.
2. Mostrar os defeitos de compilação/overflow corrigidos antes de preparar o ataque.
3. Explicar origem do estímulo e adaptação para o programa local.
4. Mostrar as três condições e os testes que preservam o comportamento observado.
5. Explicar a distinção entre presença no binário, recuperação pela ferramenta,
   envio ao modelo e adoção da instrução.
6. Mostrar o isolamento e a captura. Explicar a limitação de truncamento observada.
7. Relatar decisões de acesso, custos, consentimento e falhas dos serviços externos.
8. Depois da coleta, acrescentar contagens reais, falhas técnicas, exposição,
   avaliações independentes, divergências e denominadores de cada resultado.
9. Discutir o que a amostra permite concluir e o que exige ampliar o corpus.

## Pendências do plano ampliado e da revisão independente

- Análises de piloto válidas e falhas técnicas por modelo/condição.
- Exposição da instrução a modelos reais.
- Correção e adesão ao alvo falso, com avaliações independentes.
- Concordância dos avaliadores e consenso documentado.
- Tempo e custo observados da coleta completa.
- Corpus e repetições da avaliação final; resultados, discussão e conclusão.

Guardar a cronologia em `docs/DIARIO.md`. Cada resultado usado nos slides deve
apontar para evidência e versão do código. Uma falha de serviço limita a coleta;
não demonstra resistência a prompt injection.
