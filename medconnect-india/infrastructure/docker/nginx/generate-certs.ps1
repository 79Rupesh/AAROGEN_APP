# Generate Self-Signed TLS Certificates for Development / Testing
# MedConnect India Nginx Reverse Proxy

$CertDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$CertsPath = Join-Path $CertDir "certs"

if (-not (Test-Path $CertsPath)) {
    New-Item -ItemType Directory -Path $CertsPath | Out-Null
    Write-Host "Created certificates directory at: $CertsPath"
}

$KeyFile = Join-Path $CertsPath "medconnect.key"
$CrtFile = Join-Path $CertsPath "medconnect.crt"

if ((Test-Path $KeyFile) -and (Test-Path $CrtFile)) {
    Write-Host "[INFO] Certificates already exist at $CertsPath. Skipping generation."
    exit 0
}

Write-Host "Generating self-signed TLS certificates for localhost, 127.0.0.1, and medconnect.local..."

# Check if OpenSSL is available
if (Get-Command openssl -ErrorAction SilentlyContinue) {
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 `
        -keyout $KeyFile -out $CrtFile `
        -subj "/CN=localhost/O=MedConnect India/C=IN" `
        -addext "subjectAltName=DNS:localhost,DNS:medconnect.local,IP:127.0.0.1"
    Write-Host "[SUCCESS] Generated certificates via OpenSSL:"
    Write-Host "  Key: $KeyFile"
    Write-Host "  Crt: $CrtFile"
} else {
    Write-Host "[WARN] openssl not found in PATH. Generating certificate using PowerShell New-SelfSignedCertificate..."
    $cert = New-SelfSignedCertificate -DnsName "localhost", "medconnect.local" -CertStoreLocation "cert:\CurrentUser\My" -NotAfter (Get-Date).AddYears(1)
    
    # Export certificate public key PEM
    $certBytes = $cert.Export([System.Security.Cryptography.X509Certificates.X509ContentType]::Cert)
    $certPem = "-----BEGIN CERTIFICATE-----`n" + [System.Convert]::ToBase64String($certBytes, [System.Base64FormattingOptions]::InsertLineBreaks) + "`n-----END CERTIFICATE-----"
    [System.IO.File]::WriteAllText($CrtFile, $certPem)

    Write-Host "[SUCCESS] Generated public certificate: $CrtFile"
    Write-Host "[NOTE] For full private key export on Windows without OpenSSL, install OpenSSL or provision Let's Encrypt."
}
