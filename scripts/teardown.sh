#!/usr/bin/env bash
# Remove everything Paala created in AWS, in one go.
#
#   AWS_PROFILE=paala scripts/teardown.sh
#
# Order: unhook the Telegram webhook, empty the data bucket, delete the SAM stack, delete the Amplify app,
# delete the two SSM parameters. Asks once before deleting. Prints no secrets.
set -euo pipefail

export AWS_REGION="${AWS_REGION:-ap-south-1}"
STACK="${STACK:-paala}"
APP_NAME="${APP_NAME:-paala}"

aws sts get-caller-identity --query Account --output text >/dev/null \
  || { echo "Not signed in. Run: aws login --profile \$AWS_PROFILE"; exit 1; }

bucket=$(aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='DataBucketName'].OutputValue" --output text 2>/dev/null || true)
app_id="${APP_ID:-$(aws amplify list-apps --query "apps[?name=='$APP_NAME'].appId | [0]" --output text 2>/dev/null || true)}"

echo "This deletes, in $AWS_REGION:"
echo "  - the Telegram webhook (the bot stops answering)"
echo "  - stack '$STACK' and everything in it: Lambdas, API, DynamoDB tables, state machine, schedules"
echo "  - all objects in bucket '${bucket:-none}'"
echo "  - Amplify app '${APP_NAME}' (${app_id:-not found})"
echo "  - SSM parameters /paala/telegram-token and /paala/webhook-secret"
read -r -p "Type 'delete' to go on: " answer
[ "$answer" = "delete" ] || { echo "Stopped. Nothing deleted."; exit 1; }

token=$(aws ssm get-parameter --name /paala/telegram-token --with-decryption \
  --query Parameter.Value --output text 2>/dev/null || true)
if [ -n "$token" ]; then
  curl -s -o /dev/null "https://api.telegram.org/bot${token}/deleteWebhook" && echo "Webhook removed."
fi
unset token

if [ -n "$bucket" ] && [ "$bucket" != "None" ]; then
  aws s3 rm "s3://$bucket" --recursive --only-show-errors && echo "Bucket emptied."
fi

sam delete --stack-name "$STACK" --region "$AWS_REGION" --no-prompts && echo "Stack deleted."

if [ -n "$app_id" ] && [ "$app_id" != "None" ]; then
  aws amplify delete-app --app-id "$app_id" >/dev/null && echo "Amplify app deleted."
fi

aws ssm delete-parameters --names /paala/telegram-token /paala/webhook-secret >/dev/null \
  && echo "SSM parameters deleted."

echo "Done. Budgets and the SAM artifacts bucket (aws-sam-cli-managed-default) are left in place."
