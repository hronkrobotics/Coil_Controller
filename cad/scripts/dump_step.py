import os
import cadquery as cq, pickle, time
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.BRepTools import BRepTools
t=time.time()
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True)
r.ReadFile(os.environ.get("COIL_STEP", "COIL_CONTROL_SYSTEM.step")); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(lab):
    a = TDataStd_Name()
    return a.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), a) else "?"
roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
root = roots.Value(1)
seq = TDF_LabelSequence(); st.GetComponents_s(root, seq)
import os
os.makedirs("brep_src", exist_ok=True)
for i in range(1, seq.Length()+1):
    lab = seq.Value(i)
    nm = name(lab)
    loc = st.GetLocation_s(lab)
    ref = TDF_Label(); st.GetReferredShape_s(lab, ref)
    nm2 = name(ref)
    s = st.GetShape_s(ref).Moved(loc)
    fn = f"brep_src/top{i}.brep"
    BRepTools.Write_s(s, fn)
    print(i, nm, "|", nm2, fn)
print("t", time.time()-t)
