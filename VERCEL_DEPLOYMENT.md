# 🚀 Deploy to Vercel

## ⚠️ Important Notes

**Vercel has limitations for Flask apps:**
- ❌ **No persistent file storage** (PDFs will be lost after function timeout)
- ❌ **10-second timeout** for serverless functions
- ❌ **Limited memory** (1GB max)
- ❌ **No background processing**

**For production use, consider Railway or Render instead.**

## 🛠️ Vercel Setup

### Method 1: Deploy via GitHub (Recommended)

1. **Go to [vercel.com](https://vercel.com)**
2. **Sign up with GitHub**
3. **Click "New Project"**
4. **Import your GitHub repository**: `chhaviiiii/CPP`
5. **Configure:**
   - **Framework Preset:** Other
   - **Build Command:** `pip install -r requirements-vercel.txt`
   - **Output Directory:** Leave empty
   - **Install Command:** `pip install -r requirements-vercel.txt`
6. **Deploy**

### Method 2: Deploy via CLI

1. **Install Vercel CLI:**
   ```bash
   npm i -g vercel
   ```

2. **Login to Vercel:**
   ```bash
   vercel login
   ```

3. **Deploy:**
   ```bash
   vercel
   ```

4. **Follow the prompts:**
   - **Set up and deploy?** → Yes
   - **Which scope?** → Your account
   - **Link to existing project?** → No
   - **Project name?** → survey-analysis-app
   - **Directory?** → ./
   - **Override settings?** → No

## 📁 File Structure for Vercel

```
├── api/
│   └── index.py          # Main Flask app (Vercel entry point)
├── static/               # CSS, JS files
├── templates/            # HTML templates
├── survey_analyzer.py    # Analysis engine
├── vercel.json          # Vercel configuration
├── requirements-vercel.txt
└── README.md
```

## ⚡ Quick Deploy Commands

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy
vercel

# Deploy to production
vercel --prod
```

## 🔍 Troubleshooting

### Common Issues:

1. **Function timeout**: Reduce file processing or use smaller files
2. **Memory limit**: Optimize your analysis code
3. **File storage**: Files are temporary, consider cloud storage
4. **Import errors**: Check all dependencies are in requirements-vercel.txt

### Debug Commands:
```bash
# Check deployment status
vercel ls

# View logs
vercel logs

# Remove deployment
vercel remove
```

## 🎯 Your App Will Be Available At:
`https://your-project-name.vercel.app`

## 🆘 Need Help?
- Check Vercel dashboard for build logs
- Ensure all Python dependencies are listed
- Test locally first with `python api/index.py`

## 🚨 Alternative: Use Railway or Render

For better Flask support with persistent storage:

### Railway:
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

### Render:
1. Connect your GitHub repo
2. Choose "Web Service"
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `python app.py`
