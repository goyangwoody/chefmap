# AWS S3 배포 스크립트
# 사용법: .\deploy.ps1

$BUCKET_NAME = "your-domain.com"  # 여기에 S3 버킷 이름 입력
$CLOUDFRONT_ID = ""               # CloudFront 배포 ID (선택사항)

Write-Host "🔨 빌드 중..." -ForegroundColor Yellow
npm run build

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 빌드 실패!" -ForegroundColor Red
    exit 1
}

Write-Host "☁️ S3에 업로드 중..." -ForegroundColor Yellow
aws s3 sync ./dist/public s3://$BUCKET_NAME --delete

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 업로드 실패!" -ForegroundColor Red
    exit 1
}

# CloudFront 캐시 무효화 (배포 ID가 있는 경우)
if ($CLOUDFRONT_ID) {
    Write-Host "🔄 CloudFront 캐시 무효화 중..." -ForegroundColor Yellow
    aws cloudfront create-invalidation --distribution-id $CLOUDFRONT_ID --paths "/*"
}

Write-Host "✅ 배포 완료!" -ForegroundColor Green
