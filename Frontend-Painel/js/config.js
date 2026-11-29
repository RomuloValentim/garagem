/* Endereço da API. Servido pelo Flask (porta 5000) usa a mesma origem;
   em outro endereço (ex.: Netlify) preencha API_PRODUCAO com a URL pública da API. */
// preencha quando o front estiver em outro endereço que não seja o da API (ex.: Netlify)
const API_PRODUCAO = ''; // ex.: 'https://garagem-api.onrender.com'
// API = endereço do servidor; CONECTAR = false deixa as telas só de "prévia", sem chamar a API
window.GARAGEM_CFG = {
  API: API_PRODUCAO || (location.port === '5000' ? location.origin : 'http://127.0.0.1:5000'),
  CONECTAR: true
};
