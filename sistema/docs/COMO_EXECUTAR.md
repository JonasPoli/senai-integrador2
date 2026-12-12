# Como executar o sistema no terminal (com a chave do Gemini)

Este guia mostra o passo a passo para rodar no terminal: a API, a tela, o agente com o Gemini, os testes e as evidências. Os comandos estão em **PowerShell**, o terminal padrão do Windows e do VS Code. No Git Bash, veja o quadro ao final.

> **Segurança:** a chave do Gemini é uma senha. Ela fica **só** em variável de ambiente. Nunca a coloque em arquivo do projeto (nem em `.env`), em código, no chat, em captura de tela ou no capítulo. O sistema lê a chave de `GEMINI_API_KEY` e nunca a exibe.

---

## 1. Abrir a pasta do sistema

```powershell
cd "C:\caminho\para\Tema - Logística\sistema"
pip install -r requirements.txt        # só na primeira vez
```

## 2. Colocar a chave

Há duas formas. Escolha **uma**.

### Forma A: só para o terminal aberto (some ao fechar)

```powershell
$env:GEMINI_API_KEY = "COLE-A-CHAVE-AQUI"
```

Vale apenas para o terminal onde você digitou. Rode **a API e o agente nesse mesmo terminal**, ou repita o comando em cada terminal novo.

### Forma B: permanente para o seu usuário do Windows

```powershell
[Environment]::SetEnvironmentVariable("GEMINI_API_KEY", "COLE-A-CHAVE-AQUI", "User")
```

Depois disso, **feche e abra o VS Code**: todas as janelas, não basta recarregar. A partir daí, todo terminal novo já tem a chave.

> Dica: digite o comando, cole a chave e aperte Enter. Depois, rode `Clear-History` e feche o terminal, para a chave não ficar no histórico de comandos.

### Conferir sem mostrar a chave

```powershell
python -c "import os; print('definida' if os.environ.get('GEMINI_API_KEY') else 'NAO definida')"
```

## 3. Subir a API (terminal 1)

```powershell
python -m uvicorn api.servidor:app --port 8000
```

Deixe esse terminal aberto. Na primeira vez, a API lê os 18 arquivos de vendas e cria `cache/`. Ela está pronta quando aparecer `Application startup complete`. A documentação interativa fica em http://127.0.0.1:8000/docs.

> Com a chave definida, a busca nos manuais (RAG) passa a usar os embeddings do Gemini. Na primeira busca, a API gera o índice e o guarda em `cache/indice_manuais_gemini.json`.

## 4. Verificar o Gemini (terminal 2)

```powershell
python scripts/verificar_gemini.py
```

O script confere quatro coisas:

1. se a chave está definida, sem mostrar o valor;
2. se os modelos de `config/parametros.toml` (`modelo` e `modelo_embedding`) existem na sua conta. Se um não existir, ele lista alternativas: troque o nome em `config/parametros.toml` e rode de novo;
3. o limite de "sem fonte" do RAG com os embeddings do Gemini. Se ele sugerir outro valor, ajuste `[rag] limite_similaridade_gemini` e **reinicie a API** (Ctrl+C no terminal 1 e rode o passo 3 de novo);
4. se o agente responde em `modo=gemini` e se todos os números da resposta vieram das ferramentas (`não rastreados=[]`).

O resultado fica em `saidas/verificacao_gemini.json`, sem a chave. Ao final, ele mostra `Resultado: OK`.

## 5. Perguntar ao agente pelo terminal

```powershell
python -m agente.agente "Quanto comprar do I12 em 24/08/2026 se o fornecedor atrasar 7 dias?"
```

A última linha mostra o modo (`gemini` ou `deterministico`), as ferramentas chamadas e a verificação dos números. Sem a chave, o agente funciona no modo determinístico e avisa.

## 6. Abrir a tela de demonstração (terminal 2 ou 3)

```powershell
python -m streamlit run tela/app.py
```

Abra http://localhost:8501. Para abrir já calculada:
http://localhost:8501/?item=I12&data_revisao=2026-08-24&atraso_dias=7

Na aba "Perguntar ao agente", a legenda mostra **Modo: gemini** quando a chave está ativa. A chave precisa estar no terminal em que você rodou o Streamlit (forma A) ou no Windows (forma B).

## 7. Regerar as evidências e as capturas

Com a API e a tela no ar:

```powershell
python scripts/gerar_evidencias.py      # JSON, figuras e transcrições do agente
python scripts/evidencia_defeitos.py    # evidência dos dados defeituosos
python scripts/capturar_telas.py        # capturas da tela em saidas/telas/
python -m pytest -q                     # testes (com a API no ar, todos rodam)
```

Com a chave, `saidas/agente_transcricoes.json` passa a registrar `"modo": "gemini"`. É essa transcrição que substitui a da seção 5.5 do capítulo.

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `NAO definida` | Chave definida em outro terminal (forma A) ou VS Code não reiniciado (forma B) | Repita o passo 2 no terminal atual ou reinicie o VS Code |
| `modelo ... NÃO encontrado` | O nome do modelo mudou ou a conta não tem acesso | Use um dos nomes sugeridos pelo script em `config/parametros.toml` |
| Erro 429 / `RESOURCE_EXHAUSTED` | Cota gratuita esgotada | Espere alguns minutos e rode de novo |
| Erro 400 / 403 com `API key` | Chave inválida ou sem permissão | Gere outra chave no Google AI Studio e repita o passo 2 |
| O agente responde `modo: deterministico` com aviso "Gemini indisponível" | Qualquer erro na chamada ao Gemini | Rode `python scripts/verificar_gemini.py` para ver a etapa que falha |
| `[Errno 10048] ... 8000` ao subir a API | A porta 8000 já está em uso (outra API aberta, em outro terminal ou esquecida em segundo plano) | Feche a outra API (Ctrl+C no terminal dela) ou descubra o processo com `Get-NetTCPConnection -LocalPort 8000` e encerre com `Stop-Process -Id <OwningProcess>`. Para usar outra porta, rode a API com `--port 8001` e, em cada terminal que usa a API, defina `$env:REPOSICAO_API_URL = "http://127.0.0.1:8001"` |
| `404 Not Found` em `GET /` | Versões antigas não tinham página na raiz | Abra http://127.0.0.1:8000/docs (a raiz agora redireciona para lá) |
| A tela mostra "Dados indisponíveis" | A API não está no ar | Rode o passo 3 |
| A busca nos manuais diz "sem fonte" para perguntas que estão nos manuais | Limite de similaridade alto para os embeddings do Gemini | Ajuste o limite sugerido pelo script (passo 4) |

## No Git Bash (em vez do PowerShell)

```bash
export GEMINI_API_KEY="COLE-A-CHAVE-AQUI"     # só para este terminal
python -m uvicorn api.servidor:app --port 8000
```

Os demais comandos são iguais.
