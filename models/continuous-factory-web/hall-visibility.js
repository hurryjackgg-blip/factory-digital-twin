// GLTFLoader splits multi-material objects into child meshes. The exported
// building metadata remains on their parent, so propagate it before registering
// selectable parts.
export function prepareHallVisibility(root){
 const keys=['Equipment_ID','Hall_Layer','Facility_Shell','Hide_In_Cutaway','Hall_Beam_Overhead','Hall_Attached_To_Roof','Floor_Always_Visible','Shell_Default_Hidden'];
 root.traverse(o=>{
  if(o.parent&&o!==root){
   for(const key of keys){
    if(o.userData[key]===undefined&&o.parent.userData[key]!==undefined)o.userData[key]=o.parent.userData[key];
   }
  }
  const layer=o.userData.Hall_Layer;
  if(layer&&!o.userData.Equipment_ID)o.userData.Equipment_ID='hall_'+layer;
 });
}

export function updateHallVisibility(meshes,{shell,cutaway,showRoof,isolated,selectedKey}){
 for(const mesh of meshes){
  const data=mesh.userData;
  if(!data.Hall_Layer)continue;
  mesh.visible=data.Hall_Layer==='ground'||shell&&(data.Hall_Layer==='roof'||data.Hall_Attached_To_Roof
   ?showRoof:!cutaway||!data.Hide_In_Cutaway&&!data.Hall_Beam_Overhead);
  if(isolated&&selectedKey!==data.Equipment_ID)mesh.visible=false;
 }
}
