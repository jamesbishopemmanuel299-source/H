# MT5 Phone Cloud Terminal

This project now includes a **MetaApi cloud connection and a mobile-friendly dashboard**. You can view your MT5 account from an Android phone without keeping a Windows PC running.

## What is included

- `cloud/`: FastAPI gateway that connects to an MT5 account hosted by MetaApi.
- `cloud/static/index.html`: phone-friendly account dashboard.
- `cloud/render.yaml`: Render deployment blueprint.
- Original `../` Python/Windows MT5 bot: retained as a separate legacy desktop option.

**Important:** this cloud release is monitoring-only. It displays account information, open positions and pending orders. It does not place, modify, or close trades. Automatic trading is deliberately not enabled in this first phone release.

## 1. Create the MetaApi cloud connection

1. Open [MetaApi](https://app.metaapi.cloud/) and create an account.
2. Open the Accounts page and add your MT5 account. Select **MetaTrader 5** and use your broker's exact server name.
3. Enter your MT5 account credentials only on MetaApi's secure website. Do not send them in ChatGPT or commit them to GitHub.
4. Deploy the account and wait until its connection status is **Connected**.
5. Copy the MetaApi account ID from the account details.
6. Create an API token at [MetaApi token management](https://app.metaapi.cloud/token). Keep it private.

MetaApi docs: [Python SDK](https://github.com/metaapi/metaapi-python-sdk), [account provisioning](https://metaapi.cloud/docs/provisioning/).

## 2. Deploy the phone gateway to Render

1. Open [Render](https://render.com/) on your phone and sign in.
2. Create a **New + → Blueprint** service and connect this repository.
3. Choose branch `android-native`. Set the blueprint file to `mt5-python-bot/cloud/render.yaml` if Render asks for its location.
4. Add these private environment variables to the service:
   - `METAAPI_TOKEN`: your MetaApi API token
   - `METAAPI_ACCOUNT_ID`: the account ID from step 1
   - `APP_ACCESS_KEY`: a long random secret used to open your dashboard
5. Deploy. Wait for the service to become Live. If it fails, check Render Logs for missing credentials, an incorrect account ID, or a MetaApi connection error.

Do not put any of these values in source code, the frontend, GitHub commits, or screenshots.

## 3. Open it on Android

Open the Render service URL in Chrome. Enter the `APP_ACCESS_KEY` you set in Render. The dashboard should show your account balance, equity, free margin, open positions and orders.

The app access key is not your MT5 password. Your MT5 password is stored with MetaApi during its secure account setup and is not sent to this dashboard.

## Security and trading safety

- Start with a demo MT5 account.
- Keep the MetaApi token and app access key private; rotate them if exposed.
- Use a unique, long app access key. Render environment variables are private server-side settings.
- This dashboard is read-only in this release. No trade execution endpoint is provided.
- Cloud access depends on your MetaApi and Render availability and pricing. Check their current plans before deploying.
- This software is an educational project, not a profitable-strategy guarantee or financial advice.

## Original Windows bot

The original `bot.py` uses the official local MetaTrader5 Python package and still requires Windows with the MT5 desktop terminal. It is not the phone-only option. Use the `cloud/` service described above for phone access.
