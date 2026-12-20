"use client";
import { Trash2 } from "lucide-react";
import { deleteUser } from "@/app/admin/users/actions";

export function DeleteUser({ id, ru }: { id: number; ru: boolean }) {
  return <form action={deleteUser} onSubmit={event => { if (!window.confirm(ru ? "Удалить этот аккаунт? Записи на курсы, прогресс и избранное будут удалены. Это действие нельзя отменить." : "Delete this account? Enrollments, progress and favorites will be deleted. This cannot be undone.")) event.preventDefault(); }}>
    <input type="hidden" name="id" value={id} /><button type="submit" className="user-delete"><Trash2 size={15} aria-hidden="true" />{ru ? "Удалить" : "Delete"}</button>
  </form>;
}
