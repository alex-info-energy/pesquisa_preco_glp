"""Swagger: mês e ano herdados são informativos, nunca parâmetros da média."""

import json

from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse


def documentacao_glp(contexto, root_path=""):
    pagina = get_swagger_ui_html(
        openapi_url=f"{root_path}/openapi.json", title="API preço do GLP"
    )
    # O interceptor recebe o período confirmado pelo servidor, inclusive na resposta HTML.
    script = r"""
    const mesesGLP = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
        "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
    function atualizarCamposGLP() {
        observadorGLP.disconnect();
        document.querySelectorAll('.opblock').forEach(bloco => {
            const caminho = bloco.querySelector('.opblock-summary-path');
            const corpo = bloco.querySelector('.opblock-body');
            if (!caminho || !['/glp/regioes/v1', '/glp/mercado/v1'].includes(caminho.dataset.path) || !corpo) return;
            let campos = corpo.querySelector('[data-periodo-glp]');
            if (!campos) {
                campos = document.createElement('div');
                campos.dataset.periodoGlp = 'true';
                campos.style.padding = '20px';
                campos.innerHTML = '<p>Mês e ano herdados da última consulta de preços.</p>' +
                    '<label>Mês <input data-mes-glp readonly aria-readonly="true"></label> ' +
                    '<label>Ano <input data-ano-glp readonly aria-readonly="true"></label>';
                corpo.prepend(campos);
            }
            campos.querySelector('[data-mes-glp]').value = contextoGLP ? contextoGLP.mes : '';
            campos.querySelector('[data-ano-glp]').value = contextoGLP ? contextoGLP.ano : '';
        });
        observadorGLP.observe(document.getElementById('swagger-ui'), {childList:true, subtree:true});
    }
    const observadorGLP = new MutationObserver(atualizarCamposGLP);
    observadorGLP.observe(document.getElementById('swagger-ui'), {childList:true, subtree:true});
    """
    interceptor = """responseInterceptor: (resposta) => {
        const periodo = resposta.headers && resposta.headers['x-glp-periodo'];
        if (resposta.status === 200 && periodo) {
            const [ano, mes] = periodo.split('-').map(Number);
            contextoGLP = {mes: mesesGLP[mes - 1], ano};
            atualizarCamposGLP();
        }
        return resposta;
    },"""
    html = pagina.body.decode().replace(
        "const ui = SwaggerUIBundle({",
        "let contextoGLP = "
        + json.dumps(contexto, ensure_ascii=True)
        + ";\n"
        + script
        + "\nconst ui = SwaggerUIBundle({\n"
        + interceptor,
    )
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})
