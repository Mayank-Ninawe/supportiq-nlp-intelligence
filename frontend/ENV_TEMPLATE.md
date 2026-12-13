# SupportIQ frontend deployment environment

Add this variable in the Vercel project settings for Production and Preview. This is documentation, not a dotenv file; do not put secrets in it.

```dotenv
# Set this in Vercel Production and Preview environments after the Render API exists.
# This URL is public browser configuration, not a secret.
NEXT_PUBLIC_SUPPORTIQ_API_URL=https://YOUR-RENDER-SERVICE.onrender.com
```
