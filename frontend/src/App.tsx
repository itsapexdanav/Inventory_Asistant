import {BrowserRouter,Routes,Route} from 'react-router-dom';
import Layout from './Layout';
import {Empty} from './ui';
export default function App(){return <BrowserRouter><Routes><Route element={<Layout/>}><Route index element={<Empty>Workspace foundation ready.</Empty>}/></Route></Routes></BrowserRouter>;}
