"use client";

import { AlertCircle, ShieldCheck, UserPlus, UserX, UsersRound } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AccessDenied } from "@/components/dashboard/access-denied";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Select,
  type SelectOption,
} from "@/components/ui";
import { ApiClientError } from "@/lib/api-client";
import { useEscapeToClose } from "@/lib/use-escape-to-close";
import {
  createShopMemberRequest,
  listShopMembersRequest,
  revokeShopMemberRequest,
} from "@/lib/shop-client";
import type { ShopMember, ShopMemberRole } from "@/types/shop";

const ROLE_OPTIONS: SelectOption[] = [
  { value: "manager", label: "Manager" },
  { value: "staff", label: "Staff" },
];

const ROLE_BADGE_CLASSES: Record<ShopMember["role"], string> = {
  owner: "border-warning/50 bg-warning/10 text-warning",
  manager: "border-info/50 bg-info/10 text-info",
  staff: "border-border bg-muted text-foreground/75",
};

interface InviteFormState {
  fullName: string;
  email: string;
  password: string;
  role: ShopMemberRole;
}

function defaultInviteFormState(): InviteFormState {
  return {
    fullName: "",
    email: "",
    password: "",
    role: "staff",
  };
}

function formatJoinedDate(value: string): string {
  return new Intl.DateTimeFormat("en-PK", {
    dateStyle: "medium",
  }).format(new Date(value));
}

export function StaffModule() {
  const { session } = useAuth();
  const isOwner = session?.user.role === "owner";

  const [members, setMembers] = useState<ShopMember[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [isInviteOpen, setIsInviteOpen] = useState(false);
  const [inviteForm, setInviteForm] = useState<InviteFormState>(defaultInviteFormState());
  const [isInviting, setIsInviting] = useState(false);
  const [inviteError, setInviteError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [revokingMemberId, setRevokingMemberId] = useState<string | null>(null);

  useEscapeToClose(isInviteOpen, closeInviteModal);

  const loadMembers = useCallback(async (showLoading = true) => {
    if (showLoading) {
      setIsLoading(true);
    }
    setLoadError(null);

    try {
      const response = await listShopMembersRequest();
      setMembers(response.items);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load shop members right now.";
      setLoadError(message);
    } finally {
      if (showLoading) {
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    if (!isOwner) {
      return;
    }
    void loadMembers();
  }, [isOwner, loadMembers]);

  if (!isOwner) {
    return <AccessDenied role={session?.user.role ?? "unknown"} />;
  }

  function openInviteModal() {
    setInviteForm(defaultInviteFormState());
    setInviteError(null);
    setIsInviteOpen(true);
  }

  function closeInviteModal() {
    setIsInviteOpen(false);
    setInviteError(null);
  }

  async function handleInviteMember(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setInviteError(null);
    setActionMessage(null);

    const normalizedName = inviteForm.fullName.trim();
    const normalizedEmail = inviteForm.email.trim().toLowerCase();

    if (normalizedName.length < 2) {
      setInviteError("Enter the member's full name.");
      return;
    }

    if (!normalizedEmail.includes("@") || normalizedEmail.startsWith("@")) {
      setInviteError("Enter a valid email address.");
      return;
    }

    if (inviteForm.password.length < 8) {
      setInviteError("Temporary password must be at least 8 characters.");
      return;
    }

    setIsInviting(true);

    try {
      const member = await createShopMemberRequest({
        full_name: normalizedName,
        email: normalizedEmail,
        password: inviteForm.password,
        role: inviteForm.role,
      });
      setActionMessage(
        `${member.full_name} added as ${member.role}. Share the temporary password securely.`,
      );
      closeInviteModal();
      await loadMembers(false);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to add this member right now.";
      setInviteError(message);
    } finally {
      setIsInviting(false);
    }
  }

  async function handleRevokeMember(member: ShopMember) {
    const shouldRevoke = window.confirm(
      `Revoke ${member.full_name}'s access? They will be signed out on their next request.`,
    );
    if (!shouldRevoke) {
      return;
    }

    setLoadError(null);
    setActionMessage(null);
    setRevokingMemberId(member.id);

    try {
      await revokeShopMemberRequest(member.id);
      setActionMessage(`${member.full_name}'s access was revoked.`);
      await loadMembers(false);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to revoke this member right now.";
      setLoadError(message);
    } finally {
      setRevokingMemberId(null);
    }
  }

  if (isLoading && members.length === 0) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Staff & Roles</CardTitle>
          <CardDescription>Gathering the people who can access this shop.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  const activeMembers = members.filter((member) => member.is_active);
  const managerCount = activeMembers.filter((member) => member.role === "manager").length;
  const staffCount = activeMembers.filter((member) => member.role === "staff").length;

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Staff & Roles</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Settings</p>
          <CardTitle className="flex items-center gap-2">
            <UsersRound className="h-5 w-5 text-accent" aria-hidden />
            Staff & Roles
          </CardTitle>
          <CardDescription>
            Add managers and staff, review their access, and revoke it immediately when needed.
            Only the shop owner can manage this screen.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Active Members</p>
              <p className="mt-1 text-2xl font-semibold text-foreground">{activeMembers.length}</p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Managers</p>
              <p className="mt-1 text-2xl font-semibold text-info">{managerCount}</p>
            </div>
            <div className="rounded-(--radius) border border-border/80 bg-background/70 p-3">
              <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Staff</p>
              <p className="mt-1 text-2xl font-semibold text-foreground">{staffCount}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="inline-flex items-center gap-1 text-xs text-foreground/65">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden />
              Revoked members lose access on their next request.
            </p>
            <Button type="button" onClick={openInviteModal}>
              <UserPlus className="mr-2 h-4 w-4" aria-hidden />
              Add Member
            </Button>
          </div>

          {actionMessage ? (
            <p className="inline-flex items-center gap-1 text-sm text-success">
              <ShieldCheck className="h-4 w-4" aria-hidden />
              {actionMessage}
            </p>
          ) : null}

          {loadError ? (
            <p className="inline-flex items-center gap-1 text-sm text-danger">
              <AlertCircle className="h-4 w-4" aria-hidden />
              {loadError}
            </p>
          ) : null}
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Shop Members</CardTitle>
          <CardDescription>
            {members.length} member(s) linked to this shop.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {members.length === 0 ? (
            <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
              No members found. Add a manager or staff member to get started.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60">
              <table className="min-w-full text-sm">
                <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                  <tr>
                    <th className="px-3 py-2">Member</th>
                    <th className="px-3 py-2">Role</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2">Joined</th>
                    <th className="px-3 py-2">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {members.map((member) => {
                    const isRevoking = revokingMemberId === member.id;
                    return (
                      <tr key={member.id} className="border-b border-border/60 text-foreground/85">
                        <td className="px-3 py-3">
                          <p className="font-medium text-foreground">{member.full_name}</p>
                          <p className="text-xs text-foreground/65">{member.email}</p>
                        </td>
                        <td className="px-3 py-3">
                          <span
                            className={`rounded-full border px-2 py-1 text-xs capitalize ${ROLE_BADGE_CLASSES[member.role]}`}
                          >
                            {member.role}
                          </span>
                        </td>
                        <td className="px-3 py-3">
                          <span className="rounded-full border border-border bg-background px-2 py-1 text-xs text-foreground/75">
                            {member.is_active ? "Active" : "Revoked"}
                          </span>
                        </td>
                        <td className="px-3 py-3">{formatJoinedDate(member.created_at)}</td>
                        <td className="px-3 py-3">
                          {member.role === "owner" || !member.is_active ? (
                            <span className="text-xs text-foreground/65">—</span>
                          ) : (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              className="border-danger/50 text-danger hover:bg-danger/10"
                              disabled={isRevoking}
                              onClick={() => void handleRevokeMember(member)}
                            >
                              <UserX className="mr-1 h-3.5 w-3.5" aria-hidden />
                              {isRevoking ? "Revoking..." : "Revoke"}
                            </Button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {isInviteOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            className="absolute inset-0 bg-black/65"
            aria-label="Close member dialog"
            onClick={closeInviteModal}
          />

          <Card
            role="dialog"
            aria-modal="true"
            aria-labelledby="staff-invite-title"
            className="relative z-10 w-full max-w-lg rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/95"
          >
            <CardHeader>
              <CardTitle id="staff-invite-title">Add Shop Member</CardTitle>
              <CardDescription>
                Create a manager or staff account. Share the temporary password securely;
                the member can change it after signing in.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-3" onSubmit={handleInviteMember}>
                <div className="space-y-1.5">
                  <Label htmlFor="staff-full-name">Full Name</Label>
                  <Input
                    id="staff-full-name"
                    autoFocus
                    value={inviteForm.fullName}
                    onChange={(event) =>
                      setInviteForm((previousState) => ({
                        ...previousState,
                        fullName: event.target.value,
                      }))
                    }
                    placeholder="Ayesha Khan"
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="staff-email">Email</Label>
                  <Input
                    id="staff-email"
                    type="email"
                    value={inviteForm.email}
                    onChange={(event) =>
                      setInviteForm((previousState) => ({
                        ...previousState,
                        email: event.target.value,
                      }))
                    }
                    placeholder="ayesha@example.com"
                    required
                  />
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="staff-password">Temporary Password</Label>
                    <Input
                      id="staff-password"
                      type="password"
                      value={inviteForm.password}
                      onChange={(event) =>
                        setInviteForm((previousState) => ({
                          ...previousState,
                          password: event.target.value,
                        }))
                      }
                      placeholder="At least 8 characters"
                      minLength={8}
                      required
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="staff-role">Role</Label>
                    <Select
                      id="staff-role"
                      value={inviteForm.role}
                      options={ROLE_OPTIONS}
                      onValueChange={(value) =>
                        setInviteForm((previousState) => ({
                          ...previousState,
                          role: value as ShopMemberRole,
                        }))
                      }
                    />
                  </div>
                </div>

                {inviteError ? (
                  <p className="inline-flex items-center gap-1 text-sm text-danger">
                    <AlertCircle className="h-4 w-4" aria-hidden />
                    {inviteError}
                  </p>
                ) : null}

                <div className="flex flex-wrap justify-end gap-2">
                  <Button type="button" variant="outline" onClick={closeInviteModal}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={isInviting}>
                    {isInviting ? "Adding..." : "Add Member"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </section>
  );
}
