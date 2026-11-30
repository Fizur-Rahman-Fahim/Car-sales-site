import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Helmet } from "react-helmet-async";
import { Search } from "lucide-react";
import toast from "react-hot-toast";

import { getAdminUsers, updateAdminUser } from "../../api/admin";
import { getApiErrorMessage } from "../../api/client";
import type { AdminUser, UserRole } from "../../api/types";
import { EmptyState, ErrorState, LoadingPage } from "../../components/PageStates";
import { formatDate } from "../../lib/format";

const pageSize = 20;
const roles: UserRole[] = ["customer", "staff", "admin"];

export default function AdminUsersPage() {
  const queryClient = useQueryClient();
  const [searchText, setSearchText] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const filters = { page, page_size: pageSize, search: search || undefined };
  const users = useQuery({
    queryKey: ["admin-users", filters],
    queryFn: () => getAdminUsers(filters),
  });
  const update = useMutation({
    mutationFn: ({
      user,
      changes,
    }: {
      user: AdminUser;
      changes: Partial<Pick<AdminUser, "role" | "is_active">>;
    }) => updateAdminUser(user.id, changes),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
        queryClient.invalidateQueries({ queryKey: ["admin-dashboard"] }),
      ]);
      toast.success("User access updated.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });

  if (users.isPending) return <LoadingPage label="Loading users" />;
  if (users.isError) {
    return (
      <ErrorState
        message="User accounts could not be loaded."
        onRetry={() => void users.refetch()}
      />
    );
  }

  const totalPages = Math.ceil(users.data.count / pageSize);

  return (
    <>
      <Helmet>
        <title>Manage users | CarVault</title>
      </Helmet>
      <div className="space-y-5">
        <header>
          <h2 className="text-2xl font-black">User management</h2>
          <p className="mt-1 text-sm text-slate-600">
            Admin-only role and account activation controls.
          </p>
        </header>
        <form
          className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:flex-row"
          onSubmit={(event) => {
            event.preventDefault();
            setPage(1);
            setSearch(searchText.trim());
          }}
        >
          <label className="sr-only" htmlFor="user-search">Search users</label>
          <div className="relative flex-1">
            <Search
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
              size={17}
              aria-hidden="true"
            />
            <input
              className="form-control pl-10"
              id="user-search"
              onChange={(event) => setSearchText(event.target.value)}
              placeholder="Search name or email"
              value={searchText}
            />
          </div>
          <button className="button-secondary" type="submit">Search</button>
        </form>

        {users.data.results.length === 0 ? (
          <EmptyState
            title="No users found"
            message="Try a different search term."
          />
        ) : (
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Account</th>
                  <th className="px-4 py-3">Joined</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Account state</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.data.results.map((managedUser) => (
                  <tr key={managedUser.id}>
                    <td className="px-4 py-4">
                      <p className="font-bold">{managedUser.full_name}</p>
                      <p className="mt-1 text-xs text-slate-500">{managedUser.email}</p>
                      {!managedUser.is_verified && (
                        <p className="mt-1 text-xs font-semibold text-amber-700">
                          Email not verified
                        </p>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-slate-600">
                      {formatDate(managedUser.date_joined)}
                    </td>
                    <td className="px-4 py-4">
                      <label className="sr-only" htmlFor={`user-role-${managedUser.id}`}>
                        Role for {managedUser.full_name}
                      </label>
                      <select
                        className="form-control max-w-40"
                        disabled={update.isPending}
                        id={`user-role-${managedUser.id}`}
                        onChange={(event) =>
                          update.mutate({
                            user: managedUser,
                            changes: { role: event.target.value as UserRole },
                          })
                        }
                        value={managedUser.role}
                      >
                        {roles.map((role) => (
                          <option key={role} value={role}>{role}</option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-4">
                      <label className="inline-flex items-center gap-2 font-semibold">
                        <input
                          checked={managedUser.is_active}
                          disabled={update.isPending}
                          onChange={(event) =>
                            update.mutate({
                              user: managedUser,
                              changes: { is_active: event.target.checked },
                            })
                          }
                          type="checkbox"
                        />
                        {managedUser.is_active ? "Active" : "Inactive"}
                      </label>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {totalPages > 1 && (
          <nav className="flex items-center justify-center gap-3" aria-label="User pages">
            <button
              className="button-secondary"
              disabled={page <= 1}
              onClick={() => setPage((value) => Math.max(1, value - 1))}
              type="button"
            >
              Previous
            </button>
            <span className="text-sm text-slate-600">Page {page} of {totalPages}</span>
            <button
              className="button-secondary"
              disabled={page >= totalPages}
              onClick={() => setPage((value) => Math.min(totalPages, value + 1))}
              type="button"
            >
              Next
            </button>
          </nav>
        )}
      </div>
    </>
  );
}
