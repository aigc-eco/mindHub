/** Extensions OnlyOffice Document Server can open for edit/view. */
export const OO_OFFICE_EXTENSIONS = new Set([
  'docx', 'xlsx', 'pptx', 'doc', 'xls', 'ppt', 'odt', 'ods', 'odp',
  'docxf', 'oform', 'rtf', 'txt', 'csv', 'pdf',
])

export function officeFileExt(fileName?: string | null): string {
  return (fileName || '').toLowerCase().split('.').pop() || ''
}

export function isOfficeFile(fileName?: string | null): boolean {
  return OO_OFFICE_EXTENSIONS.has(officeFileExt(fileName))
}
