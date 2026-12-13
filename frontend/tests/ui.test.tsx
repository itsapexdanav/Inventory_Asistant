import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {MemoryRouter} from 'react-router-dom';
import {describe,it,expect,vi,beforeEach} from 'vitest';
import {ToastProvider} from '../src/ui';
import {Settings} from '../src/pages/Workspace';
import Inventory from '../src/pages/Inventory';
import Overview from '../src/pages/Overview';
import {ForecastResult} from '../src/pages/Forecasting';
import {RunDetails} from '../src/pages/Agents';
import type {Forecast} from '../src/types';
import type {ReactNode} from 'react';
function wrap(node:ReactNode){return render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false},mutations:{retry:false}}})}><MemoryRouter><ToastProvider>{node}</ToastProvider></MemoryRouter></QueryClientProvider>);}
const config={agent_mode:'fallback',gemini_configured:false,gemini_model:'configured-model',langsmith_tracing:false,langsmith_project:'inventory-assistant',synthetic_dataset:'synthetic'};
beforeEach(()=>{localStorage.clear();sessionStorage.clear();vi.restoreAllMocks();});
function mockApi(handler:(url:string)=>unknown){vi.stubGlobal('fetch',vi.fn(async(url:unknown)=>new Response(JSON.stringify(handler(String(url))),{status:200,headers:{'Content-Type':'application/json'}})));}
describe('critical UI behavior',()=>{
 it('persists theme switching and labels fallback mode',async()=>{mockApi(()=>config);wrap(<Settings/>);await screen.findByText('configured-model · API key not configured');fireEvent.change(screen.getByLabelText('Theme preference'),{target:{value:'dark'}});expect(document.documentElement.dataset.theme).toBe('dark');expect(localStorage.getItem('theme')).toBe('dark');expect(screen.getByText('fallback')).toBeInTheDocument();});
 it('validates inventory form before submitting',async()=>{mockApi(url=>url.includes('catalog')?{categories:[{id:1,name:'Category'}],suppliers:[{id:1,name:'Supplier'}]}:{items:[],total:0});wrap(<Inventory/>);fireEvent.click(screen.getByRole('button',{name:'Add product'}));fireEvent.click(screen.getByRole('button',{name:'Save product'}));await waitFor(()=>expect(screen.getAllByText(/Too small/).length).toBeGreaterThan(0));expect(screen.getByRole('dialog')).toBeInTheDocument();});
 it('shows dashboard loading and connection errors',async()=>{vi.stubGlobal('fetch',vi.fn(()=>new Promise(()=>{})));const r=wrap(<Overview/>);expect(screen.getByLabelText('Loading data')).toBeInTheDocument();r.unmount();vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new Error('offline')));wrap(<Overview/>);expect(await screen.findByRole('alert')).toHaveTextContent('Backend unavailable');});
 it('renders real model metrics and forecast limitations',()=>{const f={id:'test-run',product_id:1,horizon:7,model:'moving_average',total_demand:28,history:[{date:'2026-01-01',quantity:4}],forecast:[{date:'2026-01-02',quantity:4}],model_comparison:[{model:'moving_average',mae:1.2,rmse:1.4,wape:.1}],test_metrics:null,validation_days:7,test_days:0,warnings:['Observed sales only'],limitations:['No calibrated intervals']} as Forecast;wrap(<ForecastResult forecast={f}/>);expect(screen.getByText('1.2')).toBeInTheDocument();expect(screen.getByText('1.4')).toBeInTheDocument();expect(screen.getByText(/No calibrated intervals/)).toBeInTheDocument();});
 it('renders actual timeline event duration',async()=>{mockApi(url=>url.endsWith('/events')?[{id:1,agent:'inventory',event_type:'tool_completed',tool:'get_inventory_summary',duration_ms:12.5,summary:'Real result',success:true}]:{id:'r1',status:'completed',mode:'fallback',state:{completed_agents:['inventory'],final_response:'Grounded'}});wrap(<RunDetails id="r1"/>);expect(await screen.findByText('12.5 ms')).toBeInTheDocument();expect(screen.getByText(/Real result/)).toBeInTheDocument();});
});

it('refreshes final events when a fast run completes between polls',async()=>{
 let eventCalls=0;
 vi.stubGlobal('fetch',vi.fn(async(url:unknown)=>{
   const events=String(url).endsWith('/events');
   if(!events) await new Promise(resolve=>setTimeout(resolve,40));
   const body=events?(++eventCalls===1?[]:[{id:1,agent:'supervisor',event_type:'completed',tool:null,duration_ms:15,summary:'Final snapshot available',success:true}]):{id:'fast',status:'completed',mode:'fallback',state:{}};
   return new Response(JSON.stringify(body),{status:200});
 }));
 wrap(<RunDetails id="fast"/>);
 expect(await screen.findByText('Final snapshot available')).toBeInTheDocument();
 expect(eventCalls).toBeGreaterThanOrEqual(2);
});

it('shows local Qwen live mode without implying a Gemini key is required', async()=>{
 mockApi(()=>({...config,agent_mode:'live',llm_provider:'ollama',llm_model:'qwen-local-test',llm_configured:true}));
 wrap(<Settings/>);
 expect(await screen.findByText('Local Qwen connection')).toBeInTheDocument();
 expect(screen.getByText(/qwen-local-test.*Local Ollama service; no API key required/)).toBeInTheDocument();
 expect(screen.getByText('live',{exact:true})).toBeInTheDocument();
});

it('shows Groq live settings with generic key status and quota guidance', async()=>{
 mockApi(()=>({...config,agent_mode:'live',llm_provider:'groq',llm_model:'openai/gpt-oss-20b',llm_configured:true,gemini_configured:false}));
 wrap(<Settings/>);
 expect(await screen.findByText('Groq connection')).toBeInTheDocument();
 expect(screen.getByText(/openai\/gpt-oss-20b.*API key configured/)).toBeInTheDocument();
 expect(screen.getByText(/Test connection uses one API request/)).toBeInTheDocument();
 expect(screen.getByText('live',{exact:true})).toBeInTheDocument();
});
