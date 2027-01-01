

export function formatDatetime(datetime){
    const datetimeOptions = {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "numeric",
    minute: "numeric"
  };

  var date = new Date(datetime)

  return date.toLocaleDateString('en-GB', datetimeOptions);

}


export function getSortedDeviceGroupIds(deviceGroups){
  let configuredDeviceIds =  Object.keys(deviceGroups);
  return configuredDeviceIds.sort((a, b) => {
    {
      if (deviceGroups[a].name > deviceGroups[b].name){
        return 1;
      }
      else if (deviceGroups[a].name < deviceGroups[b].name){
        return -1;
      }
      return 0;
    }
  });
}