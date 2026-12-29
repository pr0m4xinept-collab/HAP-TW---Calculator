# HAP Continuous Development System — atualização segura

O utilizador não precisa de substituir `index.html` manualmente. A ferramenta de preparação gera o index, o Tampermonkey e o manifesto do mesmo par de ficheiros. A publicação continua dependente de validação funcional e aprovação explícita do proprietário.

## Fluxo de uma versão (executado pelo agente/desenvolvedor)

1. Trabalhar numa branch `development/**` com uma cópia local deste repositório, limpa; `git fetch origin main`. Nunca trabalhar diretamente sobre main.
2. A partir da raiz, executar `python3 tools/hap-release.py prepare /caminho/candidato.html /caminho/candidato.txt`. Os inputs ficam fora da cópia Git. O script valida sintaxe, versão, IDs da interface, identidade HTML/Tampermonkey e gera `index.html`, `release/Tampermonkey.txt` e `release/manifest.json` com SHA-256 e commit de base. Não faz push.
3. Executar `python3 tools/hap-release.py verify`. Realizar testes físicos num ambiente descartável, incluindo PT e outro mercado, mapa, dados, operações, migração, backup e Tampermonkey. Guardar resultado e evidência em `release/functional-evidence.json`, vinculados aos hashes. Não converter RC em versão estável só para passar o gate; preparar a verdadeira versão estável após validação e repetir os testes do par final.
4. Executar `python3 tools/hap-release.py verify --promotion`. RCs (`@version 2.0.113.5` etc.) são sempre bloqueadas; uma versão estável usa `2.0.113` (exemplo). O salto específico A.107→A.113 foi reconciliado porque A.108–A.112 são versões de desenvolvimento não publicadas. Outras versões saltadas ou regressões são bloqueadas.
5. Quando houver uma versão estável validada e se pretender enviar para revisão: `python3 tools/hap-release.py submit` (requer Git e GitHub CLI autenticados). O comando volta a consultar main, repete os gates, cria e confirma uma branch backup do commit publicado, e envia apenas a branch development, sem force, abrindo PR para main. Nunca faz merge, não altera main nem publica release/Pages diretamente. Se existir PR aberta, a criação pode falhar; reutilizar a PR existente depois de verificar os checks atuais. Não contornar o gate.
6. CI precisa de passar no commit/pair exato. O proprietário aprova explicitamente a merge. Recomenda-se configurar uma única vez a proteção da main com PR obrigatória, checks obrigatórios, proibição de force push e de bypass. O conector não configurou essas políticas nesta intervenção; não pressupor que estejam ativas.
7. Só depois de aprovação e merge, verificar GitHub Pages no endereço existente e validar que o HTML servido corresponde ao manifesto. Se falhar, abrir uma PR de revert para o commit anterior (backup preservado), nunca copiar dados pessoais. O utilizador conserva mapas e preferências locais; testar migração/rollback separadamente.

## Evidência funcional (não preencher com resultados simulados)

`release/functional-evidence.json`: chaves `html_sha256`, `tampermonkey_sha256`, `reviewer`, `checks`, `evidence`. Para cada chave abaixo, `checks` tem valor `passed` só após teste real e `evidence` tem uma referência/descritivo verificável do que foi executado e observado:

- map-selection
- world-source
- backup-restore
- migration
- calculators
- snipe-backtime
- tampermonkey

O ficheiro é uma declaração de testes, não uma prova automática da sua veracidade: o proprietário e o revisor devem conferir a evidência. CI não substitui testes reais. Não incluir credenciais, dados de conta ou backups de utilizador. A infraestrutura pode evoluir numa branch sem alteração do index publicado. Não existe deployment automático novo neste ramo.

## Restauro manual ou assistido

Consultar [BACKUPS.md](BACKUPS.md). As branches de backup passam a identificar a versão que está a ser guardada. A ferramenta `tools/hap-rollback.py` verifica a cópia ancestral da main, rejeita dados alterados e gera uma proposta de restauro imutável. O workflow `HAP — Restaurar versão anterior` foi preparado para utilização pelo proprietário em Actions após integração aprovada na main. Nunca faz merge; cria primeiro backup da versão atual. O restauro de dados locais continua a exigir exportação e teste de migração. Não utilizar o seletor de branches de GitHub Pages como atalho de publicação.
