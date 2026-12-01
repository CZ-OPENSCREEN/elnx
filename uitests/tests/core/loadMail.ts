import * as fs from 'node:fs/promises'

export type MailRecord = {
  to: string[]
  cc: string[]
  bcc: string[]
  reply_to: string[]
  from: string
  extra_headers: Record<string, any>
  message: string
  time: string
}

export async function readMail(address: string): Promise<MailRecord[]> {
  console.log(fs.realpath(`../.mail/${address}.jsonl`))
  const file = await fs.readFile(`../.mail/${address}.jsonl`, { encoding: 'utf8' })
  const files = file.split('\n')
  return files.filter(x => x).map(x => JSON.parse(x))
}

export async function findMail<T>(address: string, predicate: (mail: MailRecord) => T | undefined | null | false | 0 | "")
  : Promise<{mail: MailRecord, result: T} | null>
{
  const mail = await readMail(address)
  for (let i = mail.length - 1; i >= 0; i--) {
    const result = predicate(mail[i])
    if (result) {
      return {mail: mail[i], result}
    }
  }
  return null
}
