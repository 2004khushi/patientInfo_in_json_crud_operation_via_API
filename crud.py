# so what m doing is , making a document keeping like system where 
# /create -> will help in creating that patient info in json
# /view -> all patient with their infor will be o/p
# /view/id -> sirf usi patient ka detial dikhega
# /sort with query oarams -> filter lagake sorted answer dekhliya of patients list
# /update/id -> us patient ka data me update krn denge 
# /delete/id -> khali vo patient hi del hoga


from fastapi import FastAPI,Path, HTTPException, Query
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional


app = FastAPI()

class Patient(BaseModel):
    id: Annotated[str, Field(...,description='ID of patient', example='P001')]
    name: Annotated[str, Field(...,description='Name of the Patient')]
    city: Annotated[str,Field(...,description='Where Patient is living')]
    age: Annotated[int, Field(..., gt=0, lte=120)]
    gender: Annotated[Literal['male','female','others'], Field(...)]
    height: Annotated[float, Field(..., gt=0, description='in metres')]
    weight: Annotated[float, Field(..., gt=0, description='in Kgs')]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight / (self.height**2),2)
        return bmi
    
    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi<25:
            return 'Normal'
        elif self.bmi <30:
            return 'Normal'
        else:
            return 'Overweight'



class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(description='Name of the Patient', default=None)]
    city: Annotated[Optional[str],Field(description='Where Patient is living', default=None)]
    age: Annotated[Optional[int], Field(gt=0, lte=120,  default=None)]
    gender: Annotated[Optional[Literal['male','female','others']], Field(description='Write your gender', default=None)]
    height: Annotated[Optional[float], Field(gt=0, description='in metres', default=None)]
    weight: Annotated[Optional[float], Field(gt=0, description='in Kgs', default=None)]

def save_data(data):
    with open('patients.json', 'w') as fl:
        data = json.dump(data, fl)


def load_data():
    with open('patients.json', 'r') as fl:
        data = json.load(fl)
    return data    


@app.get("/")
def greet():
    return {"message": "Hello patients g!!! welcome welcome!!"}

@app.get("/about")
def info():
    return{"message": "kn ye bas vo jagah h jahape aapko saare CRUD OPRN miljaaenge krn ke liye patients info pe! with pure safety(authentication)!"}

@app.get("/view")
def view():
    data = load_data()
    return data


# iska mongodb version -> assuming ki we have db-> hospital and collection -> patients and docs as per the P001 and all with _id ofc! and patient_id = 'P001' hai ese sab dala hua h!
# use('hospital'):
# db.patients.find()


@app.get("/view/{patient_id}")
def particular_patientInfo(patient_id : str = Path(..., description="ID of patient in DB", example="P001")):  #... -> required!
    data = load_data()

    if patient_id in data:
        return data[patient_id]
    else:
        #return("message": "nhi exist krre tum") -> it was coming with 200 status code only! but that's wrong!
        raise HTTPException(status_code= 404, detail = 'Patient not found!')



# mongodb versn ->
# db.patients.find({patient_id: "POO1"})    



# Query Params -> /sort?sort_by=height     OR  /sort?sort_by=weight&order:desc
@app.get('/sort')
def sort_patients(sort_by: str = Query(..., description='sort on basis of height, weight or BMI'), order: str = Query('asc', description='sort in asc or desc order')):  #order is optional as no ...
    valid_fields = ['height', 'weight', 'bmi']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'invalid field. select from {valid_fields}')
    
    if order not in ['asc','desc']:
        raise HTTPException(status_code=400, detail='invalid field. select from asc and desc')
    

    data = load_data()
    flag_for_order = True if order == 'desc' else False
    sorted_data = sorted(data.values(), key=lambda x:x.get(sort_by, 0), reverse=flag_for_order)   #data.values() -> get all

    return sorted_data


# mongodb vrsn ->
# db.patients.find().sort({height:1}) -> asc or .sort({height:-1}) -> desc





@app.post('/create')
def create_patient(patient: Patient):

    #1. load all data
    data = load_data()

    #2. check jo data aaya h vo already exsiting to nhi?
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Account already exists!')

    #3. if new, then add it in existing all data file!
    data[patient.id] = patient.model_dump(exclude=['id']) #model_dump converts pydantic to dict


    #save into json as well
    save_data(data)


    return JSONResponse(status_code=201, content={"message": "patient succefully created!"})


#mongodb versn ->
# db.patients.insertone({})


@app.put('/update/{patient_id}')
def update_patient(*, patient_id : str = Path(..., description="ID of patient in DB", example="P001"), patient_update: PatientUpdate):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient does not exist')
    
    existing_info = data[patient_id]
    user_sent_info = patient_update.model_dump(exclude_unset=True) #exclude_unset=True -> taaki jo user ne bheja h khaali vo vaali chije hi convert ho dict me or koi nhi!

    for key,value in user_sent_info.items():
        if key in existing_info:
            existing_info[key] = value
        else:
            raise HTTPException(status_code=400, detail='This field does not exist')

    existing_info['id'] = patient_id    
    patient_pydantic_object = Patient(**existing_info)   

    final_info = patient_pydantic_object.model_dump(exclude=['id']) 

    data[patient_id] = final_info   

    save_data(data)

    return JSONResponse(status_code=200, content={"message": "successfully updated!"})    


# mongodb vrsn -> 
# db.patients.updateOne({ patient_id: "P001" }, {$set:  {city:'GNR',weight:70})


@app.delete('/delete/{patient_id}')
def delete_patientInfo(patient_id: str = Path(..., description="ID of patient in DB", example="P001")):
    data = load_data()

    if patient_id in data:
        del data[patient_id]
    else:
        raise HTTPException(status_code=404, detail='Patient does not exist')
    
    save_data(data)

    return JSONResponse(status_code=200, content={"message": "successfully Deleted!"})    


# mongodb vrsn ->
# db.patients.deleteOne({patient_id: "POO8"})  
