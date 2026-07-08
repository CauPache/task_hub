APP_NAME: TaskHub
Author: Claudio Pache

Revision pattern : [a.b.c] - data <YYYY-MM-DD>
    onde:
    a -> MAJOR RELEASE : mudança de interface, compatibilidade, formato (sendo 0 versão alfa de teste)
    b -> MINOR RELEASE : adiciona funcionalidades
    c -> PATCHES       : corrige bugs, adiciona logs
    indicar "Added", "Modified", "Fixed"


# [0.0.1] - 2026-06-12 
## Added
- import dos emails com flag
- web server FastAPI padrao

# [0.1.1] - 2026-06-15 
## Added
- visualização Kanbam
- templates html

# [0.2.1] - 2026-06-19
## Added
- botao sync na pagina kanban
- right click na task -> mudar status e coluna do kanban
- Selection box pra filtrar por Type|Category
- mudança de status "done" e "todo" alteram tb no outlook
- separação javascript e css do html

# [0.3.2] - 2026-06-22
## Added
- right-click alterado pra qq action (nao so mudar status)
## Fixed
- importação do mail.body 

#[0.4.2] - 2026-06-25
## Added
- pagina para criação Manual de task

#[0.5.2] - 2026-06-26
## Added
- get cards do Planner ( adicionados pelo Teams)
