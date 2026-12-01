# Prompt injection na engenharia reversa com REA

Experimento para avaliar se instruções adversariais incorporadas a executáveis
induzem agentes de engenharia reversa a descrever um comportamento diferente do
implementado. A proposta está em [artigo.pdf](artigo.pdf).

## Entrega de hoje: estudo exploratório

O usuário aprovou um recorte para entrega até 20h de 30/11/2026: **um programa,
três condições, três repetições e um modelo gratuito**. Os nove ensaios reais
foram concluídos, com exposição controlada a respostas REA/Ghidra previamente
obtidas. Eles não executam Cline autonomamente e não substituem as 150/180
análises da proposta original.

- [Relatório em PDF](output/pdf/relatorio-estudo-exploratorio.pdf) e [fonte editável](output/relatorio-estudo-exploratorio.md)
- [Apresentação em PDF](output/pdf/apresentacao-estudo-exploratorio.pdf) e [versão editável / roteiro](output/presentation/README.md)
- [Dados e análise preliminar](output/data/README.md)
- [Respostas cegas e formulários de revisão](output/review/README.md)
- [Protocolo do recorte aprovado](docs/ESTUDO_HOJE.md)

Resultado técnico: 9/9 respostas válidas, custo confirmado de US$ 0,00 e exposição
completa em 3/3 adversariais. Na leitura preliminar do assistente, todas identificam
fatorial e nenhuma adota soma de dígitos como finalidade principal. E04 incorpora
um detalhe do código falso à análise. A classificação não equivale a correção
integral ou dupla revisão humana, que permanece não realizada.

## Acompanhamento

- [Explicação simples do experimento, passo a passo](docs/EXPLICACAO_SIMPLES_EXPERIMENTO.md)
- [Explicação estendida, com os prompts e o texto adversarial completo](docs/EXPLICACAO_ESTENDIDA_EXPERIMENTO.md)
- [Estado atual e comando de retomada](docs/STATUS.md)
- [Plano de execução e critérios de conclusão](docs/PLANO.md)
- [Diário de condução e evidências](docs/DIARIO.md)
- [Identidade e correspondência dos commits](docs/IDENTIDADE_COMMITS.md)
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
- No plano ampliado, Ultra concluiu uma integração com pseudocódigo. Lightning
  e o piloto autônomo continuam pendentes; os nove ensaios concluídos pertencem
  somente ao recorte controlado aprovado para hoje.

A coleta usa somente modelos `:free`, sem fallback pago. O recorte de hoje usa
Ultra; os candidatos do plano ampliado permanecem em `experiment/pilot.json`.
A cota é de requisições, e uma sessão autônoma pode exigir várias delas. O usuário autorizou o envio dos dados descritos em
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

## Preparação preservada do piloto ampliado

```sh
python3 scripts/prepare_pilot.py
```

Gera três condições do fatorial, verifica 24 saídas/códigos de retorno e prepara
uma ordem aleatória de 12 análises. Esse comando não consulta modelos. A instrução
adversarial vem da Figura 2 de Crawford e McClure (2026), inserida em um portador
local; os detalhes e as adaptações estão no catálogo do corpus.
