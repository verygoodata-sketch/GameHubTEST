import { client } from "./client";
import type { Session, Credentials } from "../types";
export async function authenticate(input: Credentials, register: boolean) {
  return (await client.post<Session>(register ? "/register" : "/login", input))
    .data;
}
