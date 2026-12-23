// One ordered tree drives URLs, sidebars, search, pagination and the home directory.
export function navigation(t) {
  const group = (title, ...keys) => ({ title, keys })
  const labels = {
    flowdemo: t('FlowDemo example', 'FlowDemo 示例'),
    readme: t('Project README', '项目 README'),
    architecture: t('Architecture', '核心概念与架构'),
    embedding: t('Embed FlowLLM', '嵌入已有应用'),
    deployment: t('Deployment', '部署与服务管理'),
    troubleshooting: t('Troubleshooting', '监控与问题排查'),
    interfaces: t('CLI, HTTP, MCP and SDK', 'CLI、HTTP、MCP 与 SDK'),
    'builtin-jobs': t('Built-in jobs', '内置 Job 与参数'),
  }
  const tabs = [
    {
      id: 'start', title: t('Get started', '快速开始'),
      groups: [
        group(t('First steps', '开始使用'), 'overview', 'quickstart'),
        group(t('Hands-on examples', '动手实践'), 'flowdemo', 'web'),
      ],
    },
    {
      id: 'concepts', title: t('How it works', '工作原理'),
      groups: [
        group(t('Application structure', '应用结构'), 'architecture', 'steps'),
        group(t('Execution', '执行方式'), 'jobs', 'tasks'),
      ],
    },
    {
      id: 'guide', title: t('User guide', '使用手册'),
      groups: [
        group(t('Agent integration', 'Agent 接入'), 'skill', 'agents'),
        group(t('Operations', '部署与维护'), 'deployment', 'troubleshooting'),
      ],
    },
    {
      id: 'developers', title: t('Developers', '开发者'),
      groups: [
        group(t('Build and extend', '开发与扩展'), 'first-app', 'embedding', 'plugins'),
        group(t('Open source', '开源项目'), 'readme', 'contributing'),
      ],
    },
    {
      id: 'reference', title: t('API reference', 'API 参考'),
      groups: [
        group(t('Requests and responses', '请求与响应'), 'interfaces'),
        group(t('Settings and jobs', '配置与命令'), 'configuration', 'builtin-jobs'),
      ],
    },
  ]
  return { tabs, labels }
}
