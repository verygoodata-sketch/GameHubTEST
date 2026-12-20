import { client } from "./client";
import type { User } from "../types";
export async function me() {
  return (await client.get<User>("/me")).data;
}
export async function favorites() {
  return (await client.get<number[]>("/favorites")).data;
}
export async function save(game: number) {
  return (await client.post<number[]>("/favorites", { game })).data;
}
export async function remove(id?: number) {
  return (await client.delete<number[]>("/favorites" + (id ? `/${id}` : "")))
    .data;
}
