# HAP — Histórico de versões e recuperação

## Cópias existentes (29-12-2026)

| Versão | Ramo / commit | Estado |
|---|---|---|
| A.107 | [backup/A107-20261229](https://github.com/pr0m4xinept-collab/HAP-TW---Calculator/tree/backup/A107-20261229) · `53068fb12c9c5543c4185ab507b8855f3c2e7f6b` | Cópia exata do main atual; verificada |
| A.107 | [backup/pre-hap-cds-20261225](https://github.com/pr0m4xinept-collab/HAP-TW---Calculator/tree/backup/pre-hap-cds-20261225) | Cópia anterior do mesmo commit |

RC4/RC5 são candidatos locais e na Biblioteca, não backups de versões publicadas.

## Consultar manualmente uma versão

No GitHub: **Code → seletor de branches → backup/**. Escolher a branch e abrir `index.html`. Isto permite consultar ou descarregar a cópia, sem mexer na aplicação online. Lista: [Branches](https://github.com/pr0m4xinept-collab/HAP-TW---Calculator/branches).

Para restauro no site, depois de ativado o workflow na main aprovada: **Actions → HAP — Restaurar versão anterior → Run workflow → main → backup_branch → confirmar → Run workflow**. Selecionar pelo nome completo da branch. O workflow prepara uma PR; nunca faz merge. Verificar os checks da PR (pode ser necessário aprovar a execução dos workflows criados pelo token), testar migração e aprovar explicitamente o merge. Se o GitHub impedir a criação da PR, pedir ao agente para preparar a PR; não substituir index diretamente na main.

O botão ainda não está disponível na main: o workflow foi preparado apenas em `development/hap-cds`. Requer primeira integração aprovada e configuração que permita à GitHub Actions criar PRs. Não há deployment novo.

## Garantias

- Cada publicação preparada pelo comando `submit` cria uma branch `backup/A<versão antiga>-before-A<versão nova>-<commit>` e confirma o commit; nunca sobrescreve uma cópia existente.
- Antes de restauro, criar e confirmar `backup/pre-restore-<commit>` da versão atual; assim também é possível voltar atrás no restauro.
- O restauro só aceita uma branch `backup/...` de um commit ancestral de main, não versões candidatas. Compara os ficheiros exatos e hashes; não permite alterações a código de infraestrutura alheio ao restauro. Ficheiros geridos: index.html e, quando existentes, o Tampermonkey, manifesto e evidência em release/. Numa cópia antiga onde não existam os ficheiros geridos, deixam de fazer parte do index restaurado.
- As cópias são referências Git do código publicado, não backups de mapas, configurações ou dados locais do jogo. Exportar o backup integral da aplicação antes da troca e testar compatibilidade de armazenamento. Nunca colocar dados privados em GitHub.
- Não apagar branches de backup. Uma operação manual direta na main não beneficia do processo; manter a proteção de main e exigir PR, checks e aprovação.

## Pedido pelo chat

"Chat, mostra-me as versões disponíveis." ou "Chat, prepara o restauro da versão A.107". O agente deve verificar main, a cópia selecionada, os hashes, criar a cópia da versão atual e preparar PR; nunca publicar sem consentimento explícito e validação. O procedimento local usa `python3 tools/hap-rollback.py prepare backup/... --fetch` numa nova branch development criada a partir de origin/main e `python3 tools/hap-rollback.py verify --fetch`; nunca no main.

A PR de restauro só passa o gate de promoção após `release/rollback-evidence.json` registar `base_commit`, `target_commit`, `reviewer`, `checks` e `evidence` para `browser`, `backup-restore` e `migration`. O agente deve registar exclusivamente ensaios reais; o proprietário pode pedir a preparação e validação sem editar ficheiros. A PR inicial fica intencionalmente bloqueada até essa etapa.
