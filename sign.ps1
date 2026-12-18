$ErrorActionPreference='Stop'
$inputBytes=[IO.File]::ReadAllBytes((Join-Path $PWD 'quotes.json'))
if($inputBytes.Length -gt 180000 -or !$env:ANON_PRICE_KEY){throw 'Missing key or unexpected input'}
$rsa=[Security.Cryptography.RSA]::Create()
try{
 $rsa.ImportPkcs8PrivateKey([Convert]::FromBase64String($env:ANON_PRICE_KEY),[ref]$null)
 $env:ANON_PRICE_KEY=$null
 $bytes=[byte[]]([Text.Encoding]::ASCII.GetBytes("AnonFilterPrices/1/")+$inputBytes)
 $sig=$rsa.SignData($bytes,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
 $body='{"signature":"'+[Convert]::ToBase64String($sig)+'","data":'+[Text.Encoding]::UTF8.GetString($inputBytes)+'}'
 [IO.File]::WriteAllText((Join-Path $PWD 'prices.json'),$body,[Text.UTF8Encoding]::new($false))
}finally{$rsa.Dispose()}
