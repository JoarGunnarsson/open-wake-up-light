<script setup>
import { ref } from 'vue'
import { GET, PUT, POST } from "../request.js"
import { useRouter} from 'vue-router';

const router = useRouter();
const props = defineProps(["device_group_id"]);

const validTypes = ref(["light"]);
const deviceGroupId = ref("");

const editMode = props.device_group_id != null;
if (editMode){
  deviceGroupId.value = props.device_group_id;
}

const unassignedDeviceGroups = ref([]);

const data = ref({
    name: null,
    ieee_addresses: [],
    type: validTypes.value[0],
});

async function getUnassignedDeviceGroups(){
  const result = await GET("/api/available_device_addresses");
  result.forEach((element) => { if (!data.value.ieee_addresses.includes(element)){unassignedDeviceGroups.value.push(element)}});
}

async function fillDeviceGroupData(){
  if (deviceGroupId.value == null){
    return;
  }

  const result = await GET("/api/device_groups/" + deviceGroupId.value);
  data.value.name = result.name;
  data.value.ieee_addresses = result.ieee_addresses;
  data.value.type = result.type;
}

function sortUnassignedDeviceGroups(){
  unassignedDeviceGroups.value.sort();
}

function addDeviceGroup(){
  if (unassignedDeviceGroups.value.length == 0){
    return;
  }
  
  data.value.ieee_addresses.push(unassignedDeviceGroups.value[0]);
  unassignedDeviceGroups.value.splice(0, 1);
}

function changeDeviceGroup(oldDeviceAddress, newDeviceAddress){
  const oldDeviceIndex = data.value.ieee_addresses.indexOf(oldDeviceAddress);
  const newDeviceIndex = unassignedDeviceGroups.value.indexOf(newDeviceAddress);

  if (oldDeviceIndex == -1 || newDeviceIndex == -1){
    return;
  }

  data.value.ieee_addresses.splice(oldDeviceIndex, 1, newDeviceAddress);
  unassignedDeviceGroups.value.splice(newDeviceIndex, 1, oldDeviceAddress);
  sortUnassignedDeviceGroups();
}

function removeDeviceGroup(index){
  if (data.value.ieee_addresses.length == 0){
    return;
  }

  unassignedDeviceGroups.value.push(data.value.ieee_addresses[index]);
  data.value.ieee_addresses.splice(index, 1);
  sortUnassignedDeviceGroups();
}

async function createDeviceGroup(){
  if (!data.value.name){
    return;
  }
  
  let url = "/api/device_groups/create";
  await POST(url, data.value);
  close();
}

async function updateDeviceGroup(){
  if (deviceGroupId.value == ""){
    return;
  }

  let url = "/api/device_groups/" + deviceGroupId.value;
  
  await PUT(url, data.value);
  close();
}

function close() {
  router.back();
}

function createSortedDeviceGroupChoices(chosenAddress){
  return [...unassignedDeviceGroups.value, chosenAddress].sort();
}

const loading = ref(true);

async function populate(){
  if (!loading.value){
    return;
  }
  
  if (editMode){
    await fillDeviceGroupData();
  }
  
  await getUnassignedDeviceGroups();

  if (!editMode && unassignedDeviceGroups.value.length > 0){
    addDeviceGroup();
  }
  loading.value = false;  
}

populate();

</script>

<template>
  <div v-if="!loading" class="alarm-edit">
    <h1 v-if="editMode">Edit Device Group:</h1>
    <h1 v-else>Add a Device Group:</h1>
    <div>
      <div class="vertical-container-element">
        <div class="button_description">Name:</div> 
        <input v-model="data.name" type="text"/>
      </div>
      
      <div class="horizontal-container vertical-container-element">
        <div class="button_description">IEEE Address(es):</div> 

        <div v-for="chosenAddress, index in data.ieee_addresses.sort()" class="small-border-container horizontal-container-element">
          <select @change="changeDeviceGroup(chosenAddress, $event.target.value)" :value="data.ieee_addresses[index]">
            <option v-for="deviceAddress in createSortedDeviceGroupChoices(chosenAddress)" :key="deviceAddress"> {{ deviceAddress }}</option>
          </select>
          <button v-if="data.ieee_addresses.length > 1" @click="removeDeviceGroup(index)">x</button>
        </div>
      </div>
      <div>
        <button @click="addDeviceGroup()" class="vertical-container-element">+</button>
      </div>
      <div>
        <select v-model="data.type" class="vertical-container-element">
          <option v-for="type in validTypes"> {{ type }}</option>
        </select>
      </div>
    </div>

    <button v-if="editMode" @click="updateDeviceGroup()">Save</button>
    <button v-else @click="createDeviceGroup()">Save</button>
    <button @click="close()">Cancel</button>
  </div>

</template>
