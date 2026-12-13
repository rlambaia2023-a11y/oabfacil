import React from "react";

// Markdown simples: **negrito**, listas com - ou *, e parágrafos
function negrito(texto: string, chave: string) {
  return texto.split(/(\*\*[^*]+\*\*)/g).map((parte, i) =>
    parte.startsWith("**") && parte.endsWith("**")
      ? <strong key={`${chave}-${i}`}>{parte.slice(2, -2)}</strong>
      : <React.Fragment key={`${chave}-${i}`}>{parte.replace(/\[\d+(,\s*\d+)*\]/g, "")}</React.Fragment>,
  );
}

export default function Markdown({ texto }: { texto: string }) {
  const blocos: React.ReactNode[] = [];
  let lista: string[] = [];
  const fecharLista = (k: string) => {
    if (lista.length) {
      blocos.push(
        <ul key={`ul-${k}`} style={{ margin: "4px 0 10px", paddingLeft: 20 }}>
          {lista.map((l, i) => <li key={i} style={{ marginBottom: 4 }}>{negrito(l, `li-${k}-${i}`)}</li>)}
        </ul>,
      );
      lista = [];
    }
  };
  texto.split("\n").forEach((bruta, i) => {
    const l = bruta.trim();
    const item = l.match(/^(?:[-*•]|\d+[.)])\s+(.+)$/);
    if (item) { lista.push(item[1]); return; }
    fecharLista(String(i));
    if (!l) return;
    const titulo = l.match(/^#{1,4}\s+(.+)$/);
    if (titulo) {
      blocos.push(<p key={i} style={{ margin: "12px 0 4px", fontWeight: 700 }}>{titulo[1].replace(/\*\*/g, "")}</p>);
      return;
    }
    blocos.push(<p key={i} style={{ margin: "0 0 8px" }}>{negrito(l, `p-${i}`)}</p>);
  });
  fecharLista("fim");
  return <div style={{ lineHeight: 1.6, fontSize: ".92rem" }}>{blocos}</div>;
}

