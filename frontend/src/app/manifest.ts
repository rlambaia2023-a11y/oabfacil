import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "OAB Fácil — Mentoria para o Exame de Ordem",
    short_name: "OAB Fácil",
    description: "Mentoria completa para a 1ª e a 2ª fase da OAB: matérias, simulados, peças e correção.",
    start_url: "/",
    display: "standalone",
    background_color: "#f4f6f9",
    theme_color: "#1e3a8a",
    orientation: "portrait-primary",
    scope: "/",
    categories: ["education"],
    icons: [
      { src: "/icon", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icon", sizes: "512x512", type: "image/png", purpose: "maskable" },
      { src: "/apple-icon", sizes: "180x180", type: "image/png", purpose: "any" },
    ],
    shortcuts: [
      { name: "1ª fase", url: "/primeira-fase", description: "Matérias e simulados da prova objetiva" },
      { name: "2ª fase", url: "/segunda-fase", description: "Peças e questões discursivas" },
      { name: "Histórico", url: "/historico", description: "Seu desempenho" },
    ],
  };
}
