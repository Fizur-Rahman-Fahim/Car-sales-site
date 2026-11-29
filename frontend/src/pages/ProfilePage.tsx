import { useEffect, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { Camera, LockKeyhole, Save, UserRound } from "lucide-react";
import { useForm } from "react-hook-form";
import { Helmet } from "react-helmet-async";
import toast from "react-hot-toast";
import { z } from "zod";

import { changePassword, updateProfile, uploadAvatar } from "../api/accounts";
import { getApiErrorMessage, getApiFieldErrors } from "../api/client";
import { useAuth } from "../auth/AuthProvider";
import { LoadingPage } from "../components/PageStates";

const profileSchema = z.object({
  full_name: z.string().trim().min(2, "Enter your full name.").max(150),
  phone: z
    .string()
    .regex(/^(01\d{9}|\+8801\d{9})$/, "Use a valid Bangladesh mobile number.")
    .or(z.literal("")),
  address: z.string().max(250),
  city: z.string().max(100),
  bio: z.string().max(500),
});

const passwordSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password."),
    new_password: z.string().min(12, "Use at least 12 characters."),
    confirm_password: z.string(),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    path: ["confirm_password"],
    message: "Passwords do not match.",
  });

type ProfileValues = z.infer<typeof profileSchema>;
type PasswordValues = z.infer<typeof passwordSchema>;

const defaultProfile: ProfileValues = {
  full_name: "",
  phone: "",
  address: "",
  city: "",
  bio: "",
};

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [avatarFile, setAvatarFile] = useState<File | null>(null);
  const [avatarPreview, setAvatarPreview] = useState("");
  const profileForm = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: defaultProfile,
  });
  const passwordForm = useForm<PasswordValues>({
    resolver: zodResolver(passwordSchema),
  });

  useEffect(() => {
    if (!user) return;
    profileForm.reset({
      full_name: user.full_name,
      phone: user.phone ?? "",
      address: user.profile.address,
      city: user.profile.city,
      bio: user.profile.bio,
    });
  }, [profileForm, user]);

  useEffect(() => {
    if (!avatarFile) {
      setAvatarPreview(user?.profile.avatar_url ?? "");
      return;
    }
    const url = URL.createObjectURL(avatarFile);
    setAvatarPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [avatarFile, user?.profile.avatar_url]);

  const saveProfile = useMutation({
    mutationFn: (values: ProfileValues) =>
      updateProfile({
        full_name: values.full_name.trim(),
        phone: values.phone,
        profile: {
          address: values.address.trim(),
          city: values.city.trim(),
          bio: values.bio.trim(),
        },
      }),
    onSuccess: (updated) => {
      setUser(updated);
      toast.success("Profile updated.");
    },
    onError: (error) => {
      const fieldErrors = getApiFieldErrors(error);
      for (const field of ["full_name", "phone"] as const) {
        if (fieldErrors[field]) {
          profileForm.setError(field, { message: fieldErrors[field] });
        }
      }
      toast.error(getApiErrorMessage(error));
    },
  });
  const saveAvatar = useMutation({
    mutationFn: (file: File) => uploadAvatar(file),
    onSuccess: (updated) => {
      setUser(updated);
      setAvatarFile(null);
      toast.success("Profile photo updated.");
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  });
  const updatePassword = useMutation({
    mutationFn: ({ current_password, new_password }: PasswordValues) =>
      changePassword({ current_password, new_password }),
    onSuccess: () => {
      passwordForm.reset();
      toast.success("Password changed.");
    },
    onError: (error) => {
      const fieldErrors = getApiFieldErrors(error);
      if (fieldErrors.current_password) {
        passwordForm.setError("current_password", {
          message: fieldErrors.current_password,
        });
      }
      if (fieldErrors.new_password) {
        passwordForm.setError("new_password", {
          message: fieldErrors.new_password,
        });
      }
      toast.error(getApiErrorMessage(error));
    },
  });

  if (!user) return <LoadingPage label="Loading your profile" />;

  const selectAvatar = (file: File | undefined) => {
    if (!file) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      toast.error("Choose a JPEG, PNG, or WebP image.");
      return;
    }
    if (file.size > 3 * 1024 * 1024) {
      toast.error("The profile image must be 3 MB or smaller.");
      return;
    }
    setAvatarFile(file);
  };

  return (
    <>
      <Helmet>
        <title>My profile | CarVault</title>
      </Helmet>
      <section className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
          Account settings
        </p>
        <h1 className="mt-2 text-3xl font-black">My profile</h1>
        <p className="mt-2 text-slate-600">
          Keep your contact details current and protect your account.
        </p>

        <div className="mt-8 grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="space-y-6">
            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
              <div className="flex items-center gap-3">
                <span className="grid size-10 place-items-center rounded-xl bg-blue-50 text-blue-800">
                  <UserRound size={19} aria-hidden="true" />
                </span>
                <div>
                  <h2 className="text-lg font-black">Personal information</h2>
                  <p className="text-sm text-slate-500">{user.email}</p>
                </div>
              </div>
              <form
                className="mt-6 space-y-4"
                onSubmit={profileForm.handleSubmit((values) =>
                  saveProfile.mutate(values),
                )}
                noValidate
              >
                <div>
                  <label className="form-label" htmlFor="full_name">
                    Full name
                  </label>
                  <input
                    className="form-control"
                    id="full_name"
                    autoComplete="name"
                    aria-invalid={Boolean(profileForm.formState.errors.full_name)}
                    {...profileForm.register("full_name")}
                  />
                  {profileForm.formState.errors.full_name && (
                    <p className="form-error">
                      {profileForm.formState.errors.full_name.message}
                    </p>
                  )}
                </div>
                <div>
                  <label className="form-label" htmlFor="phone">
                    Mobile number
                  </label>
                  <input
                    className="form-control"
                    id="phone"
                    autoComplete="tel"
                    aria-invalid={Boolean(profileForm.formState.errors.phone)}
                    {...profileForm.register("phone")}
                  />
                  {profileForm.formState.errors.phone && (
                    <p className="form-error">
                      {profileForm.formState.errors.phone.message}
                    </p>
                  )}
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="form-label" htmlFor="city">
                      City
                    </label>
                    <input
                      className="form-control"
                      id="city"
                      autoComplete="address-level2"
                      {...profileForm.register("city")}
                    />
                  </div>
                  <div>
                    <label className="form-label" htmlFor="address">
                      Address
                    </label>
                    <input
                      className="form-control"
                      id="address"
                      autoComplete="street-address"
                      {...profileForm.register("address")}
                    />
                  </div>
                </div>
                <div>
                  <label className="form-label" htmlFor="bio">
                    About me <span className="font-normal text-slate-400">(optional)</span>
                  </label>
                  <textarea
                    className="form-control min-h-24 resize-y"
                    id="bio"
                    {...profileForm.register("bio")}
                  />
                  {profileForm.formState.errors.bio && (
                    <p className="form-error">
                      {profileForm.formState.errors.bio.message}
                    </p>
                  )}
                </div>
                <button
                  className="button-primary"
                  disabled={saveProfile.isPending}
                  type="submit"
                >
                  <Save size={16} aria-hidden="true" />
                  {saveProfile.isPending ? "Saving…" : "Save profile"}
                </button>
              </form>
            </section>
          </div>

          <div className="space-y-6">
            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-black">Profile photo</h2>
              <div className="mt-5 flex items-center gap-4">
                {avatarPreview ? (
                  <img
                    alt="Profile"
                    className="size-16 rounded-2xl object-cover"
                    src={avatarPreview}
                  />
                ) : (
                  <div className="grid size-16 place-items-center rounded-2xl bg-slate-100 text-slate-400">
                    <UserRound size={26} aria-hidden="true" />
                  </div>
                )}
                <div>
                  <label className="button-secondary cursor-pointer">
                    <Camera size={16} aria-hidden="true" /> Choose image
                    <input
                      accept="image/jpeg,image/png,image/webp"
                      className="sr-only"
                      onChange={(event) => selectAvatar(event.target.files?.[0])}
                      type="file"
                    />
                  </label>
                  <p className="mt-2 text-xs text-slate-500">JPEG, PNG or WebP · Max 3 MB</p>
                </div>
              </div>
              {avatarFile && (
                <div className="mt-4 flex gap-2">
                  <button
                    className="button-primary"
                    disabled={saveAvatar.isPending}
                    onClick={() => saveAvatar.mutate(avatarFile)}
                    type="button"
                  >
                    {saveAvatar.isPending ? "Uploading…" : "Upload photo"}
                  </button>
                  <button
                    className="button-secondary"
                    onClick={() => setAvatarFile(null)}
                    type="button"
                  >
                    Discard
                  </button>
                </div>
              )}
            </section>

            <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-3">
                <span className="grid size-10 place-items-center rounded-xl bg-amber-50 text-amber-800">
                  <LockKeyhole size={19} aria-hidden="true" />
                </span>
                <h2 className="text-lg font-black">Change password</h2>
              </div>
              <form
                className="mt-6 space-y-4"
                onSubmit={passwordForm.handleSubmit((values) =>
                  updatePassword.mutate(values),
                )}
                noValidate
              >
                {(
                  [
                    ["current_password", "Current password", "current-password"],
                    ["new_password", "New password", "new-password"],
                    ["confirm_password", "Confirm new password", "new-password"],
                  ] as const
                ).map(([name, label, autoComplete]) => (
                  <div key={name}>
                    <label className="form-label" htmlFor={name}>
                      {label}
                    </label>
                    <input
                      autoComplete={autoComplete}
                      className="form-control"
                      id={name}
                      type="password"
                      aria-invalid={Boolean(passwordForm.formState.errors[name])}
                      {...passwordForm.register(name)}
                    />
                    {passwordForm.formState.errors[name] && (
                      <p className="form-error">
                        {passwordForm.formState.errors[name]?.message}
                      </p>
                    )}
                  </div>
                ))}
                <button
                  className="button-primary"
                  disabled={updatePassword.isPending}
                  type="submit"
                >
                  <LockKeyhole size={16} aria-hidden="true" />
                  {updatePassword.isPending ? "Updating…" : "Update password"}
                </button>
              </form>
            </section>
          </div>
        </div>
      </section>
    </>
  );
}
