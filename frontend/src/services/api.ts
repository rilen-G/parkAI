import type {Health,Result} from '../types/detection'
const parse=async(r:Response)=>{const body=await r.json().catch(()=>({}));if(!r.ok)throw new Error(body?.detail?.message||'Processing failed. Please try again.');return body}
export const getHealth=async():Promise<Health>=>parse(await fetch('/api/health'))
export const processImage=async(file:File):Promise<Result>=>{const data=new FormData();data.append('image',file);return parse(await fetch('/api/process-image',{method:'POST',body:data}))}
