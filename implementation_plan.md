# Plano de Implementação: Configuração Dinâmica do Nome do Escritório

## Objetivo
Permitir que o sistema seja **White-Label** (genérico) por padrão, mas que exija a configuração do nome do escritório no primeiro acesso via emulador 3270. O nome configurado será salvo permanentemente e exibido no cabeçalho das telas principais e nos recibos. Também deve ser possível alterar ou remover esse nome a partir da tela de login. O sistema **não permitirá** o acesso ao login sem que um nome esteja configurado.

## Mudanças Propostas

### 1. Persistência de Dados (`config.py`)
- Criar a função `get_firm_name()` que lê o arquivo `data/firm_name.txt`.
- Criar a função `set_firm_name(name)` que salva o nome no arquivo. Se o nome for vazio, o arquivo é apagado (ou fica vazio).

### 2. Nova Tela: Configuração do Escritório (`screens/firm_setup.py`)
- Criar `create_firm_setup_screen(msg_erro="", current_name="")`.
- Tela simples com um campo obrigatório: `NOME DO ESCRITORIO ===> [                     ]`.
- Instruções: "Pressione ENTER para salvar". "PF4: Apagar nome atual".

### 3. Máquina de Estados do Servidor (`network/server.py`)
- **Conexão Inicial**: Ao invés de ir direto para `LOGIN`, o sistema verificará `get_firm_name()`.
  - Se estiver vazio: `screen = "FIRM_SETUP"`.
  - Se existir: `screen = "LOGIN"`.
- **Estado FIRM_SETUP**:
  - Lê o campo de texto preenchido.
  - Se o usuário pressionar `PF4` (Apagar): Chama `set_firm_name("")` e recarrega a tela de setup pedindo um nome (pois não pode prosseguir sem um).
  - Se o usuário preencher algo e der `ENTER`: Chama `set_firm_name(nome)` e avança para a tela `LOGIN`.
  - Se der `ENTER` vazio: Mostra erro "NOME E OBRIGATORIO".
- **Estado LOGIN**:
  - Adicionar suporte à tecla `PF4` para mudar para o estado `FIRM_SETUP`.

### 4. Atualização Dinâmica das Telas Existentes
- **`screens/login.py`**:
  - Substituir o cabeçalho estático por `make_header(get_firm_name().upper() + " - SISTEMA DE GESTAO", ...)`.
  - Adicionar no rodapé: `PF4: Configurar / Alterar Nome do Escritorio`.
- **`screens/main_menu.py`**:
  - Atualizar o cabeçalho da mesma forma para exibir o nome configurado.
- **`utils/recibo.py`**:
  - Onde dizia "SISTEMA DE GESTAO JURIDICA", passará a imprimir o nome configurado no topo do recibo.
- **`main.py`**:
  - Atualizar o banner do terminal (CMD) para mostrar o nome do escritório, se já estiver configurado.

## User Review Required

> [!IMPORTANT]
> **Comportamento de Remoção**: No seu pedido, você mencionou: *"caso queira mudar/apagar o nome completamente... O sistema NÃO ABRE sem colocar um nome primeiro"*.
> Da forma como planejei, se o usuário escolher **"Apagar"** na tela de configuração, o nome é deletado do sistema, mas ele ficará **preso na tela de configuração** até digitar um novo nome. Ele não conseguirá ir para o Login e nem usar o sistema sem preencher. Está correto esse fluxo?

## Verification Plan

- [ ] Iniciar o servidor com o arquivo `data/firm_name.txt` inexistente.
- [ ] Conectar via pw3270 e verificar se cai direto na tela `FIRM_SETUP`.
- [ ] Tentar dar Enter sem nome -> Deve dar erro.
- [ ] Colocar o nome "Advocacia Teste" -> Deve salvar e ir para o Login.
- [ ] Verificar se o nome "ADVOCACIA TESTE" aparece no topo do Login.
- [ ] No Login, apertar `PF4` -> Deve voltar para o setup.
- [ ] No setup, apertar `PF4` (apagar) -> Deve apagar o nome e pedir um novo obrigatoriamente.
