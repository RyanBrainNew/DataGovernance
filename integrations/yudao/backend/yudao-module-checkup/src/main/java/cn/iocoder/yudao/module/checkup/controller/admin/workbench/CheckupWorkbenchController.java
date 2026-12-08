package cn.iocoder.yudao.module.checkup.controller.admin.workbench;

import cn.iocoder.yudao.framework.common.pojo.CommonResult;
import cn.iocoder.yudao.module.checkup.service.CheckupServiceClient;
import com.fasterxml.jackson.databind.JsonNode;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.annotation.Resource;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import static cn.iocoder.yudao.framework.common.pojo.CommonResult.success;

@Tag(name = "管理后台 - 体检工作台")
@RestController
@RequestMapping("/checkup/workbench")
public class CheckupWorkbenchController {

    @Resource
    private CheckupServiceClient checkupServiceClient;

    @GetMapping("/{projectId}")
    @Operation(summary = "获得体检项目工作台聚合数据")
    @PreAuthorize("@ss.hasPermission('checkup:project:query')")
    public CommonResult<JsonNode> getWorkbench(@PathVariable("projectId") String projectId) {
        return success(checkupServiceClient.getWorkbench(projectId));
    }
}
