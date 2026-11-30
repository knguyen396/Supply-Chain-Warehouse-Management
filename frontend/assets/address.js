let cachedDirectory;

export function loadAddressDirectory() {
  cachedDirectory ??= fetch("/assets/vietnam-addresses.json")
    .then((response) => {
      if (!response.ok) throw new Error();
      return response.json();
    })
    .then(({ provinces }) => provinces)
    .catch(() => {
      cachedDirectory = undefined;
      throw new Error("Không tải được danh mục địa chỉ. Vui lòng thử lại.");
    });
  return cachedDirectory;
}

export function matchAddress(address, provinces) {
  const parts = address.split(", ");
  const province = provinces.find(({ name }) => name === parts.at(-1));
  const ward = province?.wards.find(([, name]) => name === parts.at(-2));
  const street = parts.slice(0, -2).join(", ");
  return province && ward && street.trim() ? { province: province.code, ward: ward[0], street } : null;
}

export function formatAddress(street, provinceCode, wardCode, provinces) {
  const province = provinces.find(({ code }) => code === provinceCode);
  const ward = province?.wards.find(([code]) => code === wardCode);
  if (!street?.trim() || !province || !ward) {
    throw new Error("Nhập số nhà và tên đường, rồi chọn đúng tỉnh/thành phố và phường/xã/đặc khu.");
  }
  return [street.trim(), ward[1], province.name].join(", ");
}
