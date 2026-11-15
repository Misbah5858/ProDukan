"use client";

import { AlertCircle, CheckCircle2, Palette, RefreshCcw, Settings2, ShieldCheck, Store } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/auth/AuthProvider";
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
import {
  fetchUserProfileRequest,
  updateUserProfileRequest,
} from "@/lib/auth-client";
import { ApiClientError } from "@/lib/api-client";
import {
  DEFAULT_INTERFACE_PREFERENCES,
  loadInterfacePreferences,
  saveInterfacePreferences,
  type InterfacePreferences,
} from "@/lib/preferences";
import {
  fetchShopProfileRequest,
  updateShopProfileRequest,
} from "@/lib/shop-client";
import { useTheme } from "@/theme/ThemeProvider";
import type { UserProfile } from "@/types/auth";
import type { ShopProfile } from "@/types/shop";

interface ProfileFormState {
  fullName: string;
  phone: string;
  bio: string;
}

interface ShopFormState {
  name: string;
  address: string;
  contactEmail: string;
  contactPhone: string;
}

const ALERT_PREFERENCE_OPTIONS: SelectOption[] = [
  { value: "on", label: "Show alerts" },
  { value: "off", label: "Hide alerts" },
];

export function SettingsModule() {
  const { session } = useAuth();
  const { theme, presets, setPreset } = useTheme();
  const isOwner = session?.user.role === "owner";

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [shopProfile, setShopProfile] = useState<ShopProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [profileForm, setProfileForm] = useState<ProfileFormState>({
    fullName: "",
    phone: "",
    bio: "",
  });
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileMessage, setProfileMessage] = useState<string | null>(null);

  const [shopForm, setShopForm] = useState<ShopFormState>({
    name: "",
    address: "",
    contactEmail: "",
    contactPhone: "",
  });
  const [isSavingShop, setIsSavingShop] = useState(false);
  const [shopError, setShopError] = useState<string | null>(null);
  const [shopMessage, setShopMessage] = useState<string | null>(null);

  const [preferences, setPreferences] = useState<InterfacePreferences>(
    DEFAULT_INTERFACE_PREFERENCES,
  );
  const [preferencesMessage, setPreferencesMessage] = useState<string | null>(null);

  const loadSettings = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);

    try {
      const [profileResponse, shopResponse] = await Promise.all([
        fetchUserProfileRequest(),
        fetchShopProfileRequest(),
      ]);
      setProfile(profileResponse);
      setProfileForm({
        fullName: profileResponse.full_name,
        phone: profileResponse.phone ?? "",
        bio: profileResponse.bio ?? "",
      });
      setShopProfile(shopResponse);
      setShopForm({
        name: shopResponse.name,
        address: shopResponse.address ?? "",
        contactEmail: shopResponse.contact_email ?? "",
        contactPhone: shopResponse.contact_phone ?? "",
      });
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load your settings right now.";
      setLoadError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSettings();
  }, [loadSettings]);

  useEffect(() => {
    setPreferences(loadInterfacePreferences());
  }, []);

  async function handleSaveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setProfileError(null);
    setProfileMessage(null);

    const normalizedName = profileForm.fullName.trim();
    const normalizedPhone = profileForm.phone.trim();
    const normalizedBio = profileForm.bio.trim();

    if (normalizedName.length < 2) {
      setProfileError("Full name must have at least 2 characters.");
      return;
    }

    if (normalizedPhone.length > 30) {
      setProfileError("Phone must be 30 characters or fewer.");
      return;
    }

    if (normalizedBio.length > 280) {
      setProfileError("Bio must be 280 characters or fewer.");
      return;
    }

    setIsSavingProfile(true);

    try {
      const updatedProfile = await updateUserProfileRequest({
        full_name: normalizedName,
        phone: normalizedPhone || null,
        bio: normalizedBio || null,
      });
      setProfile(updatedProfile);
      setProfileForm({
        fullName: updatedProfile.full_name,
        phone: updatedProfile.phone ?? "",
        bio: updatedProfile.bio ?? "",
      });
      setProfileMessage("Profile saved.");
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save your profile right now.";
      setProfileError(message);
    } finally {
      setIsSavingProfile(false);
    }
  }

  async function handleSaveShop(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!isOwner) {
      return;
    }

    setShopError(null);
    setShopMessage(null);

    const normalizedName = shopForm.name.trim();
    const normalizedAddress = shopForm.address.trim();
    const normalizedEmail = shopForm.contactEmail.trim();
    const normalizedPhone = shopForm.contactPhone.trim();

    if (normalizedName.length < 2) {
      setShopError("Shop name must have at least 2 characters.");
      return;
    }

    if (normalizedEmail && !normalizedEmail.includes("@")) {
      setShopError("Contact email must be a valid email address.");
      return;
    }

    if (normalizedPhone.length > 30) {
      setShopError("Contact phone must be 30 characters or fewer.");
      return;
    }

    setIsSavingShop(true);

    try {
      const updatedShop = await updateShopProfileRequest({
        name: normalizedName,
        address: normalizedAddress || null,
        contact_email: normalizedEmail || null,
        contact_phone: normalizedPhone || null,
      });
      setShopProfile(updatedShop);
      setShopMessage("Shop profile saved.");
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save the shop profile right now.";
      setShopError(message);
    } finally {
      setIsSavingShop(false);
    }
  }

  function handleSavePreferences() {
    saveInterfacePreferences(preferences);
    setPreferencesMessage("Notification preferences saved.");
  }

  if (isLoading && !profile) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Settings</CardTitle>
          <CardDescription>Gathering your profile and shop details.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (loadError && !profile) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Settings Unavailable</CardTitle>
          <CardDescription>{loadError}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={() => void loadSettings()} variant="outline">
            <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  if (!profile) {
    return null;
  }

  const presetOptions: SelectOption[] = presets.map((preset) => ({
    value: preset.id,
    label: preset.name,
  }));

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Profile & Settings</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Settings</p>
          <CardTitle className="flex items-center gap-2">
            <Settings2 className="h-5 w-5 text-accent" aria-hidden />
            Profile & Settings
          </CardTitle>
          <CardDescription>
            Keep your profile, shop details, and workspace preferences up to date.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <span className="rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
            Role: {profile.role}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden />
            {profile.email_verified ? "Email verified" : "Email not verified"}
          </span>
          <span className="rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
            Account: {profile.is_active ? "Active" : "Inactive"}
          </span>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Your Profile</CardTitle>
          <CardDescription>
            Email and role are managed by the shop owner; name, phone, and bio are yours.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={handleSaveProfile}>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="settings-full-name">Full Name</Label>
                <Input
                  id="settings-full-name"
                  value={profileForm.fullName}
                  onChange={(event) =>
                    setProfileForm((previousState) => ({
                      ...previousState,
                      fullName: event.target.value,
                    }))
                  }
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="settings-email">Email (read-only)</Label>
                <Input id="settings-email" value={profile.email} readOnly disabled />
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="settings-phone">Phone</Label>
                <Input
                  id="settings-phone"
                  value={profileForm.phone}
                  onChange={(event) =>
                    setProfileForm((previousState) => ({
                      ...previousState,
                      phone: event.target.value,
                    }))
                  }
                  placeholder="0300 1234567"
                  maxLength={30}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="settings-bio">Bio</Label>
                <Input
                  id="settings-bio"
                  value={profileForm.bio}
                  onChange={(event) =>
                    setProfileForm((previousState) => ({
                      ...previousState,
                      bio: event.target.value,
                    }))
                  }
                  placeholder="Short note about your role"
                  maxLength={280}
                />
              </div>
            </div>

            {profileError ? (
              <p className="inline-flex items-center gap-1 text-sm text-danger">
                <AlertCircle className="h-4 w-4" aria-hidden />
                {profileError}
              </p>
            ) : null}

            {profileMessage ? (
              <p className="inline-flex items-center gap-1 text-sm text-success">
                <CheckCircle2 className="h-4 w-4" aria-hidden />
                {profileMessage}
              </p>
            ) : null}

            <Button type="submit" disabled={isSavingProfile}>
              {isSavingProfile ? "Saving..." : "Save Profile"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Store className="h-4 w-4 text-accent" aria-hidden />
            Shop Profile
          </CardTitle>
          <CardDescription>
            {isOwner
              ? "These details appear on customer-facing pages and invoices."
              : "Only the shop owner can edit shop details; you can review them here."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={handleSaveShop}>
            <fieldset disabled={!isOwner} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="settings-shop-name">Shop Name</Label>
                  <Input
                    id="settings-shop-name"
                    value={shopForm.name}
                    onChange={(event) =>
                      setShopForm((previousState) => ({
                        ...previousState,
                        name: event.target.value,
                      }))
                    }
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="settings-shop-slug">Shop Slug (read-only)</Label>
                  <Input id="settings-shop-slug" value={shopProfile?.slug ?? ""} readOnly disabled />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="settings-shop-address">Address</Label>
                <Input
                  id="settings-shop-address"
                  value={shopForm.address}
                  onChange={(event) =>
                    setShopForm((previousState) => ({
                      ...previousState,
                      address: event.target.value,
                    }))
                  }
                  maxLength={200}
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="settings-shop-email">Contact Email</Label>
                  <Input
                    id="settings-shop-email"
                    type="email"
                    value={shopForm.contactEmail}
                    onChange={(event) =>
                      setShopForm((previousState) => ({
                        ...previousState,
                        contactEmail: event.target.value,
                      }))
                    }
                    maxLength={255}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="settings-shop-phone">Contact Phone</Label>
                  <Input
                    id="settings-shop-phone"
                    value={shopForm.contactPhone}
                    onChange={(event) =>
                      setShopForm((previousState) => ({
                        ...previousState,
                        contactPhone: event.target.value,
                      }))
                    }
                    maxLength={30}
                  />
                </div>
              </div>
            </fieldset>

            {shopError ? (
              <p className="inline-flex items-center gap-1 text-sm text-danger">
                <AlertCircle className="h-4 w-4" aria-hidden />
                {shopError}
              </p>
            ) : null}

            {shopMessage ? (
              <p className="inline-flex items-center gap-1 text-sm text-success">
                <CheckCircle2 className="h-4 w-4" aria-hidden />
                {shopMessage}
              </p>
            ) : null}

            {isOwner ? (
              <Button type="submit" disabled={isSavingShop}>
                {isSavingShop ? "Saving..." : "Save Shop Profile"}
              </Button>
            ) : null}
          </form>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Palette className="h-4 w-4 text-accent" aria-hidden />
            Preferences
          </CardTitle>
          <CardDescription>
            Theme choices apply to this browser. Notification preferences control in-app
            low-stock alerts.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="settings-theme">Theme</Label>
              <Select
                id="settings-theme"
                value={theme.id}
                options={presetOptions}
                onValueChange={(value) => setPreset(value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="settings-alerts">Low-stock Alerts</Label>
              <Select
                id="settings-alerts"
                value={preferences.showLowStockAlerts ? "on" : "off"}
                options={ALERT_PREFERENCE_OPTIONS}
                onValueChange={(value) =>
                  setPreferences((previousState) => ({
                    ...previousState,
                    showLowStockAlerts: value === "on",
                  }))
                }
              />
            </div>
          </div>

          {preferencesMessage ? (
            <p className="inline-flex items-center gap-1 text-sm text-success">
              <CheckCircle2 className="h-4 w-4" aria-hidden />
              {preferencesMessage}
            </p>
          ) : null}

          <Button type="button" variant="outline" onClick={handleSavePreferences}>
            Save Preferences
          </Button>
        </CardContent>
      </Card>
    </section>
  );
}
