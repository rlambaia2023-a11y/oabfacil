import { makeRoutes } from "@/lib/proxy";

const r = makeRoutes("auditoria");
export const GET = r.GET;
export const POST = r.POST;
