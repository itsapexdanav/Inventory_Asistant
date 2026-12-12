import {BrowserRouter,Routes,Route} from 'react-router-dom';
import Layout from './Layout';
import Overview from './pages/Overview';
import Inventory from './pages/Inventory';
import DataManagement from './pages/DataManagement';
import Forecasting from './pages/Forecasting';
import Restocking from './pages/Restocking';
import {Alerts,Scenarios} from './pages/Planning';
import {Empty} from './ui';
export default function App(){return <BrowserRouter><Routes><Route element={<Layout/>}><Route index element={<Overview/>}/><Route path="inventory" element={<Inventory/>}/><Route path="data" element={<DataManagement/>}/><Route path="forecasting" element={<Forecasting/>}/><Route path="restocking" element={<Restocking/>}/><Route path="alerts" element={<Alerts/>}/><Route path="scenarios" element={<Scenarios/>}/><Route path="*" element={<Empty>Page not found.</Empty>}/></Route></Routes></BrowserRouter>;}
