import { makeRoutes } from "@/lib/proxy";

// A IA pode levar até ~2 min para gerar questões, resumos ou propostas
export const maxDuration = 120;

const r = makeRoutes("oab");
export const GET = r.GET;
export const POST = r.POST;
export const PATCH = r.PATCH;
export const PUT = r.PUT;
export const DELETE = r.DELETE;
