# Runs a one-off command in the production image on Fargate (migrations by default).
#   .\run-task.ps1                                              -> alembic upgrade head
#   .\run-task.ps1 python -m scripts.webhook_doctor <connection_id>
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Command
)

$ErrorActionPreference = "Stop"
$region = "ap-south-1"
if (-not $Command -or $Command.Count -eq 0) { $Command = @("alembic", "upgrade", "head") }

Push-Location $PSScriptRoot
try {
    $cluster = terraform output -raw cluster_name
    $taskDef = terraform output -raw migrate_task_definition
    $subnets = (terraform output -json public_subnet_ids | ConvertFrom-Json) -join ","
    $securityGroup = terraform output -raw tasks_security_group_id
}
finally {
    Pop-Location
}

$overrides = @{ containerOverrides = @(@{ name = "migrate"; command = $Command }) } |
    ConvertTo-Json -Depth 5 -Compress
$overridesFile = Join-Path ([System.IO.Path]::GetTempPath()) "fincore-overrides.json"
[System.IO.File]::WriteAllText($overridesFile, $overrides, (New-Object System.Text.UTF8Encoding($false)))

$taskArn = aws ecs run-task --region $region --cluster $cluster --task-definition $taskDef `
    --launch-type FARGATE `
    --network-configuration "awsvpcConfiguration={subnets=[$subnets],securityGroups=[$securityGroup],assignPublicIp=ENABLED}" `
    --overrides "file://$overridesFile" `
    --query "tasks[0].taskArn" --output text
if (-not $taskArn -or $taskArn -eq "None") { throw "run-task did not start a task" }

Write-Host "Started $taskArn - waiting for it to finish (about a minute)..."
aws ecs wait tasks-stopped --region $region --cluster $cluster --tasks $taskArn

$exitCode = aws ecs describe-tasks --region $region --cluster $cluster --tasks $taskArn `
    --query "tasks[0].containers[0].exitCode" --output text
$taskId = $taskArn.Split("/")[-1]
Start-Sleep -Seconds 5  # logs arrive a moment after the task stops
Write-Host "---- output ----"
(aws logs get-log-events --region $region --log-group-name "/ecs/fincore" `
    --log-stream-name "migrate/migrate/$taskId" --query "events[].message" --output text) -replace "`t", "`n"
Write-Host "Exit code: $exitCode"
if ($exitCode -ne "0") { exit 1 }