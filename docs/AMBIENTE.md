# Ambiente local e reprodução

Receita verificada neste macOS arm64. Nenhuma configuração de modelo autenticada
foi utilizada; os diagnósticos a seguir não fazem inferência nem comprovam que
Cline consegue concluir uma análise.

## Ferramentas fixadas

| Ferramenta | Versão | Local |
| --- | --- | --- |
| Node | 24.22.1 | `build/tooling` |
| REA | 7.0.0 | `build/tooling` |
| Cline CLI | 3.0.76 | `build/tooling` |
| Ghidra | 12.2 | `build/analysis` |
| Temurin JDK | 25.0.5.1+2, macOS aarch64 | `build/analysis` |

As dependências npm estão em `tooling/package-lock.json`. As URLs e os hashes das
distribuições de Ghidra/JDK estão em `tooling/analysis-artifacts.json`.

## Preparar

```sh
sh scripts/install_tooling.sh
python3 scripts/install_analysis.py
python3 scripts/configure_cline.py
```

A instalação de Ghidra/JDK baixa aproximadamente 706 MB de arquivos comprimidos,
verifica seus SHA256 antes da extração e compila o descompilador com `make -j2`
para arm64. Os downloads são mantidos em cache em `build/downloads`.

O wrapper `scripts/rea.sh` usa os caminhos de `build/analysis/paths.json`, sem
substituir `GHIDRA_INSTALL_DIR` ou `JAVA_HOME` explicitamente definidos no ambiente.
O wrapper de Cline usa o perfil `build/cline-profile`, sem aprovação automática
de ferramentas. As configurações locais e possíveis segredos desse perfil não
são versionados.

## Diagnosticar

```sh
sh scripts/rea.sh --version
sh scripts/cline.sh --version
sh scripts/rea.sh doctor --provider ghidra --json
sh scripts/rea.sh mcp doctor --json
```

O diagnóstico do provedor e o teste do adaptador MCP passaram. O segundo
confirmou 274 ferramentas e 6 prompts no catálogo esperado. Ele não valida a
conexão de um cliente: essa integração continua sendo um passo próprio.

No sandbox do ambiente de execução, a primeira tentativa falhou por impedir a escrita do cache
Swift em `~/.cache/clang`. Uma tentativa com variáveis de cache não resolveu.
Mesmo após compilar o helper, o sandbox impediu a verificação de lançamento do
JDK (`baseline_unavailable`). Os diagnósticos completos passaram quando executados
fora desse sandbox, sem modificar o código do REA ou suas políticas.

## Acesso aos modelos

Modelos e provedor pretendidos estão em `experiment/pilot.json`; justificativas
em `docs/DECISOES.md`. Com a arquitetura instrumentada, a chave OpenRouter deverá
estar disponível ao coordenador na variável `OPENROUTER_API_KEY`, sem ser herdada
pelo Cline isolado. O cliente usa endpoint de loopback e token local.

Não colar chaves no chat ou em arquivos versionados. A ausência de variável de
ambiente neste processo não comprova ausência de conta do usuário no serviço.
Os testes mínimos autenticados confirmaram os dois modelos, rota DeepInfra e
chamada de ferramenta com seleção automática. Houve custo mínimo informado pela
API, registrado em `docs/evidencias/2026-11-30-conectividade-api.json`. A integração
com dados dos binários e as doze análises aguardam autorização específica de
exportação solicitada pela revisão automática; ver `docs/EXPORTACAO.md`.
Os testes com fixture local continuam separados em `docs/INTEGRACAO.md`.

## Preparar os artefatos

```sh
python3 scripts/prepare_pilot.py
python3 scripts/check_decompilation.py
```

A segunda operação inicia REA/Ghidra e pode precisar ser executada fora do sandbox
do ambiente de execução. Os binários ficam em `build/pilot/public`; fontes gerados, gabaritos,
manifesto, ordem aleatória e saídas de descompilação ficam em `build/pilot/private`.
Essa separação de diretórios é organização, não isolamento de acesso. O preparador
`scripts/session_workspace.py` e os testes de `docs/ISOLAMENTO.md` acrescentam o
bloqueio real de leitura. A configuração final deve usar esse caminho, sem executar
o Cline diretamente na raiz do repositório.

Reexecutar `prepare_pilot.py` reutiliza a preparação existente quando as entradas
e hashes conferem. Se for necessário recompilar, usar `--rebuild` explicitamente
e repetir a checagem de descompilação. `make clean` remove somente os binários
de referência e UBSan; preserva ferramentas e downloads.
