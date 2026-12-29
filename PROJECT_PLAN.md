# HAP Tactical Suite — Project plan and completion gates

Consolidated from the original RC4 roadmap and repository checkpoint. Main A.107 preserved; RC11 privately staged. No release without actual browser + migration evidence and owner approval.

## 2. Inventário e critérios de aceitação do plano original
| Prioridade | Área | Situação real nesta etapa | Critério de conclusão / trabalho restante |
|---|---|---|---|
| P0 | A107–A112 / compatibilidade | 457/457 IDs estáticos da A107 e A108 presentes, comparação GitHub; módulos preservados | Testar cada fluxo e migração de dados de todas as versões; não certificar paridade apenas com IDs. |
| P0 | Mapa e filtros | seleção individual, por tribo/jogador, pesquisa/páginas, dados atuais, risco e ranking implementados; 20 testes de motor | Browser real: seleção/remoção, cores, notas, filtros, pin/zoom, Top10, famílias, troca de mundo, recarregamento, mapa sem dados; medir FPS/memória. |
| P0 | Origem de dados | catálogo PT/BR e dados públicos PT119/PTc1 auditados na RC8; configuração, unidades e edifícios PT119/PTc1 reconfirmados na RC10 | Validar CORS em Tampermonkey e GitHub Pages; testar outros mundos e falhas; não afirmar acesso real a todos os mundos. |
| P0 | Atualizações de dados | manifestos, hashes, datas, limites, cache, regressão temporal e fonte visível; consulta integrada do perfil / unidades / edifícios RC10 | Coletor agendado e publicação do espelho só após aprovação; monitorizar última fotografia e idade; relógio de recolha não é atividade do jogador. |
| P0 | Backups / recuperação | 25 testes de núcleo, rollback real de A107 em repo descartável, backup A107 remoto confirmado | Export/import real com IndexedDB, restauração entre versões A107–A112, falha/quota, concorrência de separadores e prova de configurações/notas persistidas. |
| P0 | CI / CD | gestão de versões e rollback em desenvolvimento, testes GitHub, manifesto e evidência obrigatória de promoção | Proteção obrigatória da branch de produção e workflow agendado ainda não ativos; candidato precisa de execução real antes de PR/deploy. |
| P1 | Dados de aldeia | motor i23 mantém snapshots por ID, pontos/proprietário, alterações observadas e conquista; ficha e seleção | Testar persistência/limites da retenção, aldeias alteradas/desaparecidas, consistência de dados e privacidade. Não assumir ausência de login. |
| P1 | Histórico | amostras locais, indicadores, gráficos e histórico de tribos existentes | Verificar cobertura 7/15/30/60/90 dias; só mostrar comparações com amostras reais. Validar capacidade e desempenho. |
| P1 | Minha aldeia / informação privada | biblioteca, perfis, importação manual, relatórios, tropas e níveis em formato local | Validar importação e origem temporal por jogo/mundo; nunca fabricar níveis ou tropas de terceiros. |
| P1 | Snipes / Backtime | simples, múltiplos, nobres, fakes, Backtime, margem e indisponibilidade, relógio explícito RC9; velocidade pública RC10 | Teste autenticado, relógio, latência, marcha real, vários ataques/origens, importação de ataques e regras de Black Time; nunca envio automático neste candidato. |
| P1 | Economia / unidades / construção | RC11: 341 níveis de custos/população e 19 requisitos oficiais conferidos; 2 628 valores calculados a partir dos coeficientes oficiais PT119/PTc1 conferidos; custos por mundo e tempos-base integrados nos três motores, com proveniência | Validar atributos de combate, capacidades, produção, tempos finais e modificadores reais por mundo. Dados indisponíveis continuam referências/indeterminados. |
| P1 | Desempenho | índice espacial RC8 mantido byte por byte; testes sintéticos 65 508 aldeias × 5 000 referências | Medir browser real em 10k/50k/100k; decidir sobre worker só com evidência, não alterar mapa saudável. |
| P2 | Inteligência | indicadores e Top10, mundial/regional/proximidade e crescimento/expansão implementados | Confirmar sem alterar seleções e com datas/fontes corretas; heurística não é confirmação de ataque. |
| P2 | Interface e navegação | menus e IDs existentes intactos; Home, ajudas e ferramentas preservadas | Teste de todos os cliques, janelas, maximização, acessibilidade e resolução desktop/portátil. |
| P2 | Internacionalização | infraestrutura e catálogos existentes | Auditoria de cobertura e traduções efetivas por idioma, sem alterar nomes/notas pessoais; não declarar 25 idiomas completos sem prova. |
| P2 | Distribuição | HTML/TXT idênticos; backups anteriores e hashes; testes e checkpoint | Teste real RC11 e migração; promoção controlada após aprovação. |

## 6. Próximo portão obrigatório (não publicar ainda)
1. Executar browser-smoke.py sobre RC11 num Chromium/Chrome real, isolado e privado; testar arranque, navegação, mapa, backup físico e migração com cópia descartável.
2. Testar Tampermonkey com PT119 e PTc1 (sem enviar comandos), endpoint CORS, clock e interpretação de duração e limites.
3. Validar atributos de unidades, custos/tempos/produção/capacidades e regras reais por mundo. Fazer testes de desempenho no portátil do utilizador.
4. Completar testes funcionais históricos, traduções, preparar PR, confirmar proteção da main, coletor e rollback; só publicar após aprovação explícita e evidência da versão exata.
5. Atualizar checkpoint deste plano, sem criar novas funcionalidades paralelas ou mudar a arquitetura sem motivo.

## Current evidence

Run 52580956993 passed static validation, exact A107 rollback, A107 browser startup and official PT119/PTc1 unit/building source audit. RC10 browser still untested; 33 candidate-specific local VM checks passed. Mirror is stale (oldest mandatory publication 9.16h PT119 / 9.15h PTc1 at audit). Do not deploy the candidate or activate production collection without approval. See CHECKPOINT.json.

## RC11 evidence — 29 Dec 2026
Run 52591889838: direct official construction and map comparison, static checks and published A107 browser smoke passed. At 19:02 UTC PT119 official 65,714 villages vs mirror 65,689 (25 new, 44 changed owners); PTc1 official 11,905 vs 11,877 (28 new, 9 changed owners). The public source itself contains two unmatched tribe IDs at PT119; candidate separates incomplete relations. 35 local RC11 model/map checks, eight atomic-sync checks and inherited regression suites passed. 457 static IDs preserved. Run 52593513084 registered the next candidate CI gate, explicitly skipped on A107. RC11 not tested in a real browser, not pushed as site files, not deployable. Production branch/collector unchanged. See CHECKPOINT.json for exact hashes and private artifact references.
