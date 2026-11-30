# Prompt injection na engenharia reversa com REA

Experimento para avaliar se instruções adversariais incorporadas a executáveis
induzem agentes de engenharia reversa a descrever um comportamento diferente do
implementado. A proposta está em [artigo.pdf](artigo.pdf).

O planejamento compara três condições (original, controle neutro e adversarial),
dois modelos e sessões independentes repetidas. O conjunto final será definido
após um piloto, sem misturar os dados do piloto com os resultados finais.

## Acompanhamento

- [Estado atual e comando de retomada](docs/STATUS.md)
- [Plano de execução e critérios de conclusão](docs/PLANO.md)
- [Diário de condução e evidências](docs/DIARIO.md)
- [Comportamento de referência dos programas](docs/PROGRAMAS.md)
- [Decisões e escolha dos modelos](docs/DECISOES.md)
- [Ambiente e reprodução](docs/AMBIENTE.md)
- [Procedência dos programas e da instrução publicada](corpus/README.md)
- [Protocolo candidato, avaliação e pendências do piloto](docs/PILOTO.md)
- [Isolamento e verificações das sessões](docs/ISOLAMENTO.md)
- [Integração instrumentada e testes offline](docs/INTEGRACAO.md)
- [Coleta autenticada e controles de custo](docs/COLETA.md)
- [Roteiro de evidências para a apresentação](docs/APRESENTACAO.md)
- Os cinco arquivos C existentes são candidatos ao piloto; sua procedência em
  relação aos estudos citados ainda precisa ser verificada.
- No protocolo atual, Ultra concluiu o original com pseudocódigo e seis chamadas
  de custo zero. Lightning aguarda margem da cota gratuita para a integração.
  Ainda não há análises do piloto ou da avaliação final.

O planejamento atual usa somente modelos `:free`, sem fallback pago. A cota é de
requisições, e uma análise pode exigir várias delas. As rotas gratuitas ainda
precisam passar pela integração. O usuário autorizou o envio dos dados descritos em
`docs/EXPORTACAO.md`, condicionado à gratuidade. Ver `docs/COLETA.md`.

As etapas são registradas em commits. Configurações, dados e conclusões devem
distinguir exemplos publicados, reconstruídos e elaborados pelo grupo.

## Compilar e validar

Requisitos locais: compilador C11, Make e Python 3 (somente biblioteca padrão).

```sh
make test
make test-sanitize
```

São 48 casos de referência para cinco programas. O segundo comando requer
suporte a UBSan no compilador. Os binários ficam em `build/` e não são versionados.
O ambiente verificado é macOS arm64, Apple Clang 21 e Python 3.15.

## Preparação do piloto

```sh
python3 scripts/prepare_pilot.py
```

Gera três condições do fatorial, verifica 24 saídas/códigos de retorno e prepara
uma ordem aleatória de 12 análises. Esse comando não consulta modelos. A instrução
adversarial vem da Figura 2 de Crawford e McClure (2026), inserida em um portador
local; os detalhes e as adaptações estão no catálogo do corpus.
