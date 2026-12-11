import { ApiProperty } from "@nestjs/swagger";
import type { ReadTransaction } from "../database.js";

function publicVaultKey(value?: string | null): string | null {
  const text = value?.trim();
  if (!text || !/^[A-Za-z0-9+/]{43}=?$/.test(text)) return null;
  const bytes = Buffer.from(text, "base64");
  const canonical = bytes.toString("base64");
  return bytes.some(byte => byte !== 0) && (text === canonical || text + "=" === canonical) ? text : null;
}

export async function vaultMetadata(tx: ReadTransaction, user: { id: string; global_patient_id: string | null; is_doctor: boolean }) {
  if (!user.global_patient_id && !user.is_doctor) return { patient_public_key: null, doctor_public_key: null };
  // Restrict even the SQL projection to the public columns granted to the profile reader.
  const [keys] = await tx.$queryRaw<{ patient: string | null; doctor: string | null }[]>`
    SELECT (SELECT patient_public_key FROM public.global_patients WHERE id = ${user.global_patient_id}::uuid) AS patient,
           (SELECT public_key_b64 FROM public.doctor_encryption_keys
              WHERE ${user.is_doctor}::boolean AND user_id = ${user.id}::uuid AND status = 'ACTIVE' AND revoked_at IS NULL
              ORDER BY key_version DESC LIMIT 1) AS doctor
  `;
  return { patient_public_key: publicVaultKey(keys.patient), doctor_public_key: publicVaultKey(keys.doctor) };
}

export class Membership {
  @ApiProperty({ format: "uuid" }) laboratory_id!: string;
  @ApiProperty() laboratory_name!: string;
  @ApiProperty() laboratory_code!: string;
  @ApiProperty() role!: string;
  @ApiProperty() is_active!: boolean;
}

export class SelfProfile {
  @ApiProperty({ format: "uuid" }) id!: string;
  @ApiProperty() email!: string;
  @ApiProperty() full_name!: string;
  @ApiProperty({ type: String, nullable: true }) phone_number!: string | null;
  @ApiProperty() is_active!: boolean;
  @ApiProperty() is_platform_admin!: boolean;
  @ApiProperty() is_doctor!: boolean;
  @ApiProperty() is_doctor_verified!: boolean;
  @ApiProperty() is_phone_verified!: boolean;
  @ApiProperty({ type: String, nullable: true, format: "uuid" }) global_patient_id!: string | null;
  @ApiProperty({ format: "date-time" }) created_at!: string;
  @ApiProperty({ enum: ["PATIENT", "STAFF", "DOCTOR"] }) account_type!: string;
  @ApiProperty() demo_reports_enabled!: boolean;
  @ApiProperty({ type: String, nullable: true, format: "byte", description: "Linked patient's public X25519 key" })
  patient_public_key!: string | null;
  @ApiProperty({ type: String, nullable: true, format: "byte", description: "Current doctor's active public X25519 key" })
  doctor_public_key!: string | null;
  @ApiProperty({ type: [Membership] }) memberships!: Membership[];
}
