## Motor de Busca Semântica de APIs
O ecossistema de tecnologia de grandes empresas costuma abrigar centenas, ou até milhares, de APIs. Conforme esse catálogo cresce, surge um gargalo crítico: a descoberta. Desenvolvedores perdem horas tentando encontrar o endpoint correto para uma tarefa, lidando com nomenclaturas confusas, documentações fragmentadas e sistemas de busca tradicionais que dependem de correspondência exata de palavras-chave.

O principal objetivo deste projeto é transformar a forma como os desenvolvedores descobrem e interagem com o catálogo de APIs da empresa, substituindo a busca mecânica por uma busca inteligente baseada em intenção.

Em vez de exigir que o usuário saiba o nome exato do recurso ou o caminho da URL (como /v1/documents/upload), o projeto introduz uma interface de busca semântica impulsionada por Inteligência Artificial. Isso permite que um desenvolvedor faça perguntas em linguagem natural, como: "Como faço para enviar uma nota fiscal em PDF?".


### 🐳 Como executar com Docker (Recomendado)
O fluxo do Docker está configurado para, ao iniciar, rodar primeiramente o script de carga de dados (load.py) e, logo em seguida, subir o servidor web (app.py).

Adiciona o HOST_DOMAIN e o AUTH_TOKEN (sensedia token) no arquivo .env

Construa a imagem Docker:

Bash
docker build -t api-catalog-search .
Execute o container (usando o arquivo .env):

Bash
docker run -p 8000:8000 --env-file .env api-catalog-search
O terminal mostrará os logs de download dos modelos de IA, extração das APIs, criação do banco de dados vetorial e, finalmente, a inicialização do Uvicorn (FastAPI) na porta 8000.

Bash
docker run -p 8000:8000 --env-file .env -e SKIP_LOAD="true" api-catalog-search
Caso deseja pular a etapa de LOAD

### 🔍 Como usar a API
Com a aplicação rodando, você pode acessar a documentação interativa (Swagger UI) fornecida nativamente pelo FastAPI através do seu navegador:

🔗 Swagger UI: http://localhost:8000/docs

Exemplo de Requisição (Endpoint /search)
Você pode fazer buscas semânticas passando a sua dúvida pelo parâmetro query.

Bash
curl -X 'GET' \\
  'http://localhost:8000/search?query=Como%20fazer%20upload%20de%20um%20documento&limit=5' \\
  -H 'accept: application/json'