export const unitName = (id) => id.replace('dump_truck', 'Truck').replace('excavator', 'Excavator').replace('person', 'Worker');

export const clock = (data, at) =>
  new Date(data.start + at * 1000).toLocaleTimeString('en-GB', { timeZone: 'Asia/Jakarta' });
