/* n8ao(틈새 그림자, CC0 1.0)를 게임에 넣을 작은 스크립트로 묶음.
   사용: node tools/build_n8ao.mjs <n8ao 2.1.2 패키지 폴더> <만들 파일>   (esbuild 필요)
   three.js는 게임에 이미 든 것을 쓰고, 안 쓰는 신경망 모드와 postprocessing 연결은 뺌 */
import {build} from 'esbuild';
const [,,pkg,out]=process.argv;
const stub={
  'three/examples/jsm/postprocessing/Pass.js':'export class Pass{constructor(){this.isPass=true;this.enabled=true;this.needsSwap=true;this.clear=false;this.renderToScreen=false;}setSize(){}render(){}dispose(){}}',
  './N8AOPostPass.js':'export const N8AOPostPass=null;',
  './NeuralDenoise.js':'export const neuralDenoiseShaderFor=()=>"",neuralModelFor=()=>null,neuralSupportedAOSamples=[],neuralSupportedDenoiseSamples=[];',
  './NeuralUpsample.js':'export const neuralUpsampleShader="";export default "";'
};
await build({
  entryPoints:[pkg+'/src/N8AOPass.js'],bundle:true,minify:true,format:'iife',globalName:'N8AO',outfile:out,charset:'utf8',legalComments:'none',
  plugins:[{name:'game',setup(b){
    b.onResolve({filter:/.*/},a=>a.path==='three'?{path:'three',namespace:'g'}:stub[a.path]?{path:a.path,namespace:'s'}:undefined);
    b.onLoad({filter:/.*/,namespace:'g'},()=>({contents:'module.exports=window.THREE;',loader:'js'}));
    b.onLoad({filter:/.*/,namespace:'s'},a=>({contents:stub[a.path],loader:'js'}));
  }}]
});
