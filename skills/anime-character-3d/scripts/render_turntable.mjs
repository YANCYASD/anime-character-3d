// Run from the web project. The page must expose window.review or window.characterReview.
import {createRequire} from 'node:module'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdir,writeFile} from 'node:fs/promises'
const [file,out,center='511',span='1057',angles='0,30,45,60,75,90,135,180,-90,-45'] = process.argv.slice(2)
if (!file || !out || !(+span>0) || ![center,span,...angles.split(',')].every(x=>Number.isFinite(+x)))
  throw Error('需要 本地HTML 新目录 [中心 高度 角度列表]')
const {chromium} = createRequire(resolve('package.json'))('playwright-core')
const browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || 'chrome',headless:true})
try {
  const page=await browser.newPage({viewport:{width:1440,height:1080},deviceScaleFactor:1})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(pathToFileURL(resolve(file)).href+'#review')
  await page.waitForFunction(()=> (window.characterReview || window.review)?.renderer?.domElement,{},{timeout:15000})
  await mkdir(out)
  for(const angle of angles.split(',').map(Number)){
    const png=await page.evaluate(async ([yaw,y,h])=>{
      const stage=window.characterReview || window.review
      await stage.view(yaw,y,h,0)
      await new Promise(requestAnimationFrame)
      stage.draw()
      return stage.renderer.domElement.toDataURL('image/png')
    },[angle,+center,+span])
    if(errors.length || !png.startsWith('data:image/png;base64,')) throw Error(errors.join(' ')||'空画布')
    await writeFile(join(out,angle+'.png'),Buffer.from(png.split(',')[1],'base64'),{flag:'wx'})
  }
} finally { await browser.close() }
