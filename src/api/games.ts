import { client } from "./client";
import type { Game } from "../types";
export async function games(params?: {
  q: string;
  genre: string;
  sort: string;
}) {
  return (await client.get<Game[]>("/games", { params })).data;
}
export async function game(id: string) {
  if (!/^\d+$/.test(id)) throw Error("Игра не найдена");
  return (await client.get<Game>(`/games/${id}`)).data;
}
