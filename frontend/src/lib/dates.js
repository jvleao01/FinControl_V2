const SAO_PAULO = new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit",
});
const MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];

export const todayISO = () => SAO_PAULO.format(new Date());

export const formatDate = (iso) => iso.split("-").reverse().join("/");

export const formatDay = (iso) => formatDate(iso).slice(0, 5);

export function monthName(month) {
  const [year, number] = month.split("-");
  return `${MONTHS[number - 1]} de ${year}`;
}

export const monthShort = (month) => MONTHS[month.split("-")[1] - 1].slice(0, 3);
