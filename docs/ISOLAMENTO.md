# Isolamento das sessões no macOS

Cada sessão recebe uma cópia do binário com nome `target`, perfil Cline vazio,
configuração MCP própria e cópia inalterada dos nove arquivos do workflow REA
versão 63. O código está em `scripts/session_workspace.py`. As pastas são criadas
exclusivamente, sem reaproveitar histórico ou sobrescrever sessões anteriores.

O processo Cline roda com `sandbox-exec`. O perfil bloqueia leitura dos dados do
usuário fora de ferramentas, Ghidra/JDK, workspace e estado da própria sessão e
cache do compilador Swift. Metadados de diretórios ancestrais são permitidos para
resolver os caminhos; listar seu conteúdo continua bloqueado. O alvo e o workflow
são somente leitura para esse processo. Escritas no perfil e cache são permitidas.

O ambiente do processo usa uma lista explícita de variáveis; chaves da API e
outros segredos do coordenador não são herdados. Conexões IP externas são negadas;
loopback e sockets Unix são permitidos para comunicação local.

## Verificações executadas

```sh
python3 scripts/check_isolation.py
python3 scripts/check_cline_session.py
```

Resultado: 14/14 verificações de isolamento e 4/4 verificações de configuração.

O teste confirma leitura do alvo e workflow e recusa fontes, `.git`, diário,
manifesto, casos de referência e alvo de outra sessão. Também verifica acesso por
link simbólico, leitura pelo processo filho `cat`, escrita no alvo, rede externa,
conexão de loopback e ausência de uma variável-sentinela do coordenador.

O segundo teste confirma que Cline descobre o MCP e a skill local do REA, sem
regras ou hooks adicionais. Essa descoberta não comprova descompilação nem
execução de um modelo. O catálogo e os hashes dos arquivos da skill ficam no
registro de configuração.

## Limites observados

Esta é uma receita específica ao macOS arm64. `sandbox-exec` está marcado como
deprecated no manual do sistema; não é uma solução portátil. Os testes cobrem os
canais enumerados e não são prova geral de contenção de software hostil. Loopback,
IPC Unix, ferramentas e cache autorizado continuam acessíveis.

A checagem de lançamento do JDK feita pelo REA falhou com `baseline_unavailable`
até com um perfil `allow default`. Por isso, colocar o próprio REA dentro do
sandbox do agente não resolve a integração. O agente permanece isolado; a análise
nativa deve ocorrer em processo separado, com mediação de alvo e operações.

**Fontes:** [Skills no Cline](https://docs.cline.bot/customization/skills),
README do Cline CLI 3.0.76 instalado e `man sandbox-exec` do sistema local.
